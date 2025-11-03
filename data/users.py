from random import choice
"""
Пользователи. Всего 7 человек.
Статусы. Всего 3 статуса, назначаются рандомно каждому пользователю.
Телефоны. Могут быть одинаковыми у разных пользователей или отсутствовать.
Эл.почты. Могут быть одинаковыми у разных пользователей или отсутствовать.
"""
usernames = ("Alice", "Bob", "Charlie", "Diana", "Joe", "Steve", "William")
statuses = ("active", "inactive", "blocked")
mail_domains = ("mail.ru", "gmail.com", "work.org")
phones = ('80938654595', '84810683612', '82593121308')
emails = ('Alice@mail.ru', 'Bob@gmail.com', 'Charlie@mail.ru')
users = [
    {
        "id": usernames.index(name),
        "name": name,
        "status": choice(statuses),
        "phone": choice(phones + (None,)),
        "email": choice(emails + (None,))
    } for name in usernames
]
