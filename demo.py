"""Демонстрація всіх функцій по черзі (зручно для запису захисту). Запуск: python demo.py"""

from bplustree import BPlusTree
from hash_fn import show_hash
from main import PHONEBOOK, names, print_search


def title(text):
    print("\n" + "=" * 70 + "\n" + text + "\n" + "=" * 70)


tree = BPlusTree()

title("1. Хеш-коди: сторінка | 10 літер по 2 цифри | довжина")
for name in ["Агада", "Заєць", "Зайченко", "Зайчатко", "Бондар", "Бондаренко"]:
    print(f"{name:12} {show_hash(name)}")

title("2. Вставка: дерево росте, вузли розщеплюються")
for i, (name, phone) in enumerate(PHONEBOOK, start=1):
    tree.insert(name, phone)
    if i in (3, 4, 10):
        print(f"\nПісля {i} записів:\n{tree.show()}")
print(f"\nУсі {len(tree)} записів, глибина {tree.depth()}:\n{tree.show()}")

title("3. Пошук за іменем")
print_search(tree, "Зайченко")
print()
print_search(tree, "Зайко")

title("4. Усі, хто після / перед заданим ім'ям")
print("Після 'Петренко':", names(tree.greater("Петренко")))
print("Перед 'Гончаренко':", names(tree.less("Гончаренко")))
print("Від 'Зай' (разом з тими, хто на 'Зай'):", names(tree.greater("Зай")))

title("5. Видалення: позичання в сусіда і злиття вузлів")
for name in ["Яковенко", "Шевченко", "Ткаченко", "Савченко"]:
    tree.delete(name)
    print(f"\nВидалили {name}:\n{tree.show()}")

title("6. Межа дерева: глибина 3, order 4 -> 48 ключів")
extra = 0
try:
    while True:
        tree.insert("Тест" + "абвгдеєжзиіїйклмнопрстуфхцчшщюя"[extra // 31] +
                    "абвгдеєжзиіїйклмнопрстуфхцчшщюя"[extra % 31], "000")
        extra += 1
except OverflowError as e:
    print(f"Додали ще {extra}, усього {len(tree)}. {e}")
