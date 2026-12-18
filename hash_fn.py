"""Хеш-функція імені для телефонного довідника.

Хеш зберігає алфавітний порядок: якщо ім'я А стоїть у словнику раніше за ім'я Б,
то hash(А) <= hash(Б). Тому в дереві, впорядкованому за хешем, люди лежать за абеткою,
і можна швидко дістати всіх, хто після чи перед заданим ім'ям.

Будова хешу (23 цифри):
    P | L1 L2 ... L10 | NN
    P      — «сторінка» довідника за першою літерою (1-9), як у паперовій телефонній книзі;
    L1-L10 — номер кожної з перших 10 літер в абетці двома цифрами (01-33), 00 якщо літер менше;
    NN     — довжина імені (кількість літер), дві цифри.

Приклад: Агада -> 1 | 01 04 01 06 01 00 00 00 00 00 | 05
"""

ALPHABET = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"          # 33 літери української абетки
LETTER_CODE = {ch: i + 1 for i, ch in enumerate(ALPHABET)}  # а=1, б=2, ..., я=33

# Сторінки довідника: поширені літери по 1-3 на цифру, рідкісні — по 4-6.
PAGES = ["аб", "вгґдеє", "жзиіїй", "к", "лмн", "опр", "ст", "уфхцч", "шщьюя"]
LETTER_PAGE = {ch: page for page, letters in enumerate(PAGES, start=1) for ch in letters}

MAX_LETTERS = 10   # скільки перших літер кодуємо


def clean(name):
    """Залишає тільки літери української абетки в нижньому регістрі (апостроф і дефіс відкидаємо)."""
    letters = [ch for ch in name.lower() if ch in LETTER_CODE]
    if not letters:
        raise ValueError(f"У імені '{name}' немає українських літер")
    return "".join(letters)


def name_hash(name):
    word = clean(name)
    page = str(LETTER_PAGE[word[0]])
    letters = "".join(f"{LETTER_CODE[ch]:02d}" for ch in word[:MAX_LETTERS]).ljust(2 * MAX_LETTERS, "0")
    length = f"{min(len(word), 99):02d}"
    return int(page + letters + length)


def show_hash(name):
    """Хеш з пробілами між частинами, щоб було зручно читати: 1 0104010601... 05."""
    h = str(name_hash(name))
    return f"{h[0]} {h[1:21]} {h[21:]}"


def decode(h):
    """Зворотний перехід: з хешу відновлюємо перші 10 літер імені (для показу ключів у дереві)."""
    digits = str(h)[1:21]
    codes = [int(digits[i:i + 2]) for i in range(0, 20, 2)]
    return "".join(ALPHABET[c - 1] for c in codes if c).capitalize()


def alpha_key(name):
    """Ключ для порівняння імен за українською абеткою (звичайне порівняння рядків ставить і, ї, є, ґ не на свої місця)."""
    return [LETTER_CODE[ch] for ch in clean(name)]
