import asyncio
import contextlib
from datetime import datetime, timedelta
from typing import Any

from fastapi import FastAPI, Query, HTTPException
from app.mock_db import query_users


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Современный способ запуска фоновых задач при старте приложения.
    """
    task = asyncio.create_task(periodic_cleanup())
    try:
        yield  # приложение работает
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


app = FastAPI(title="Mock User Service", lifespan=lifespan)

# -------------------------------
# Хранилище блокировок пользователей
# -------------------------------
locked_users: dict[int, datetime] = {}
lock_duration = timedelta(seconds=20)
lock = asyncio.Lock()

# Очередь запросов (список словарей {params, future})
waiting_requests: list[dict[str, Any]] = []


# -------------------------------
# Вспомогательные функции
# -------------------------------
async def release_user(user_id: int):
    """
    Универсальная функция разблокировки пользователя.
    Удаляет блокировку и проверяет очередь ожидания.
    """
    async with lock:
        # Удаляем блокировку
        if user_id in locked_users:
            del locked_users[user_id]

        # Проверяем, есть ли запросы, подходящие под этого пользователя
        for req in waiting_requests:
            params = req["params"]
            users = query_users(**params)
            match = next((u for u in users if u["id"] == user_id), None)
            if match:
                # Пользователь теперь снова выдан — блокируем его повторно
                locked_users[user_id] = datetime.utcnow() + lock_duration
                req["future"].set_result(match)
                waiting_requests.remove(req)
                return  # обработали одного — выходим


async def cleanup_locks():
    """Проверяет и удаляет истекшие блокировки."""
    now = datetime.utcnow()
    expired = []
    async with lock:
        for uid, until in list(locked_users.items()):
            if until <= now:
                expired.append(uid)
    # Освобождаем каждого пользователя через release_user
    for uid in expired:
        await release_user(uid)


def rank_user(user: dict) -> int:
    """
    Ранжирование пользователей:
    Чем меньше дополнительных данных у пользователя, тем выше приоритет
    """
    has_phone = user["phone"] is not None
    has_email = user["email"] is not None

    # Базовый приоритет (чем меньше данных — тем меньше значение)
    base_score = int(has_phone) + int(has_email)
    return base_score


@app.get("/user")
async def get_user(
        name: str = Query(None),
        status: str = Query(None),
        phone: str = Query(None),
        email: str = Query(None)
):
    """Возвращает список пользователей из мока (вместо реальной БД)"""
    await cleanup_locks()
    params = {"name": name, "status": status, "phone": phone, "email": email}
    users = query_users(**params)
    if not users:
        raise HTTPException(status_code=404, detail="No users found matching criteria")
    async with lock:
        available_users = [u for u in users if u["id"] not in locked_users]
        if available_users:
            # Сортируем пользователей по приоритету
            ranked_users = sorted(available_users, key=rank_user)
            # Берем первого по приоритету
            user = ranked_users[0]
            locked_users[user["id"]] = datetime.utcnow() + lock_duration
            return user
        # Все заняты — создаем future и ждём
        loop = asyncio.get_event_loop()
        future = loop.create_future()
        waiting_requests.append({
            "params": {"name": name, "status": status, "phone": phone, "email": email},
            "future": future
        })

    try:
        # Ожидаем освобождение подходящего пользователя
        user = await future
        return {"user": user}
    except asyncio.CancelledError:
        # Клиент отключился — удаляем из очереди
        async with lock:
            waiting_requests[:] = [r for r in waiting_requests if r["future"] != future]
        raise HTTPException(status_code=499, detail="Client disconnected")


@app.post("/teardown")
async def teardown(user_id: int = Query(...)):
    """Разблокирует пользователя раньше срока."""
    await release_user(user_id)
    return {"message": f"User {user_id} released"}


# -------------------------------
# Автоматическая очистка каждые N секунд
# -------------------------------
async def periodic_cleanup():
    """Фоновая задача: чистим блокировки каждые 10 секунд"""
    while True:
        await cleanup_locks()
        await asyncio.sleep(10)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
