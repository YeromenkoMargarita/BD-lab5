"""Телефонний довідник на B+ дереві. Запуск: python main.py"""

from bplustree import BPlusTree, MAX_DEPTH, ORDER
from hash_fn import show_hash

PHONEBOOK = [
    ("Агада", "050-111-22-33"), ("Бондаренко", "067-234-56-78"), ("Бойко", "093-345-67-89"),
    ("Василенко", "050-456-78-90"), ("Гончаренко", "066-567-89-01"), ("Дмитренко", "097-678-90-12"),
    ("Єрьоменко", "063-789-01-23"), ("Заєць", "050-890-12-34"), ("Зайченко", "067-901-23-45"),
    ("Зайчатко", "093-012-34-56"), ("Іваненко", "050-123-45-67"), ("Коваль", "066-234-56-70"),
    ("Ковальчук", "097-345-67-81"), ("Кравченко", "063-456-78-92"), ("Лисенко", "050-567-89-03"),
    ("Мельник", "067-678-90-14"), ("Олійник", "093-789-01-25"), ("Петренко", "050-890-12-36"),
    ("Руденко", "066-901-23-47"), ("Савченко", "097-012-34-58"), ("Ткаченко", "063-123-45-69"),
    ("Шевченко", "050-234-56-71"), ("Яковенко", "067-345-67-82"),
]


def names(records):
    return ", ".join(r[0] for r in records) or "—"


def print_search(tree, name):
    found, page = tree.search(name)
    path = " -> ".join("листок" if n.is_leaf else ("корінь" if n is tree.root else "внутрішній вузол")
                       for n in tree.trace)
    print(f"Хеш:      {show_hash(name)}")
    print(f"Шлях:     {path}  (прочитано вузлів: {len(tree.trace)})")
    print(f"Сторінка: {names([r for recs in page.records for r in recs])}")
    if found:
        for n, phone in found:
            print(f"Знайдено: {n} — {phone}")
    else:
        print("Такої людини в довіднику немає.")


def menu(tree):
    actions = {
        "1": "показати дерево", "2": "знайти за іменем", "3": "усі після імені",
        "4": "усі перед іменем", "5": "додати людину", "6": "видалити людину",
        "7": "хеш імені", "0": "вихід",
    }
    while True:
        print("\n" + "  ".join(f"{k}) {v}" for k, v in actions.items()))
        choice = input("> ").strip()
        try:
            if choice == "0":
                break
            elif choice == "1":
                print(tree.show())
                print(f"Записів: {len(tree)}, глибина: {tree.depth()} (максимум {MAX_DEPTH}), order = {ORDER}")
            elif choice == "2":
                print_search(tree, input("Ім'я: "))
            elif choice == "3":
                print("Після:", names(tree.greater(input("Ім'я: "))))
            elif choice == "4":
                print("Перед:", names(tree.less(input("Ім'я: "))))
            elif choice == "5":
                tree.insert(input("Ім'я: "), input("Телефон: "))
                print(tree.show())
            elif choice == "6":
                print("Видалено." if tree.delete(input("Ім'я: ")) else "Такої людини немає.")
                print(tree.show())
            elif choice == "7":
                print(show_hash(input("Ім'я: ")))
        except (ValueError, OverflowError) as e:
            print("Помилка:", e)


def main():
    tree = BPlusTree()
    for name, phone in PHONEBOOK:
        tree.insert(name, phone)
    print(f"Завантажено {len(tree)} записів.\n")
    print(tree.show())
    menu(tree)


if __name__ == "__main__":
    main()
