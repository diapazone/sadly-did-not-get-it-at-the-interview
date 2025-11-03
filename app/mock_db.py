import random
from data.users import users


def query_users(*, name: str = None, status: str = None, phone: str = None, email: str = None) -> list:
    """
    Имитация SQL-запроса к БД
    :param name: имя пользователя
    :param status: статус пользователя
    :param phone: телефон пользователя
    :param email: электронная почта пользователя
    :return: список всех найденных пользователей согласно заданным параметрам фильтрации
    """
    result = []
    for user in users:
        if name and user["name"] != name:
            continue
        if status and user["status"] != status:
            continue
        if phone and user["phone"] != phone:
            continue
        if email and user["email"] != email:
            continue
        result.append(user)

    # Имитируем задержку обращения к БД
    import time
    time.sleep(random.uniform(0.1, 0.5))
    return result
