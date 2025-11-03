import os
import time
from random import randint, random, choice

import pytest
import requests

from data.users import usernames, statuses, phones, emails

API_URL = os.getenv("API_URL", "http://localhost:8000")
TESTS_COUNT = 20


@pytest.fixture
def user_from_api(request):
    """
    Получает пользователя по параметрам из запроса
    и гарантированно освобождает его после теста.
    """
    query = {k: v for k, v in request.param.items() if v is not None}

    # --- Запрос пользователя ---
    resp = requests.get(f"{API_URL}/user", params=query)
    resp.raise_for_status()
    data = resp.json()

    yield data  # возвращаем данные пользователя в тест

    # --- Освобождение пользователя ---
    try:
        user_id = data.get("id") or data.get("user", {}).get("id")
        if user_id:
            requests.post(f"{API_URL}/teardown", params={"user_id": user_id})
    except Exception as e:
        print(f"[WARN] Ошибка при освобождении пользователя: {e}")


def generate_query_data(count: int):
    """Создаёт список словарей, где случайно выбран только один параметр."""
    possible_fields = ["email"]
    data_list = []

    for _ in range(count):
        chosen_field = choice(possible_fields)
        query = {"name": None, "status": None, "phone": None, "email": None}

        if chosen_field == "name":
            query["name"] = choice(usernames)
        elif chosen_field == "status":
            query["status"] = choice(statuses)
        elif chosen_field == "phone":
            query["phone"] = choice(phones)
        elif chosen_field == "email":
            query["email"] = choice(emails)

        data_list.append(query)

    return data_list


@pytest.mark.parametrize("user_from_api", generate_query_data(TESTS_COUNT), indirect=True)
def test_get_user_and_sleep(user_from_api):
    """
    Проверяет корректность выдачи и освобождения пользователя.
    """
    data = user_from_api
    time.sleep(randint(1, 10))

    if random() < 0.2:
        raise AssertionError("Test failed due to random error!")

    assert "id" in data or "user" in data, f"Некорректный ответ: {data}"
