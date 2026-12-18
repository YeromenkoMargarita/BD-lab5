"""B+ дерево як індекс телефонного довідника.

Параметри з умови:
    order (максимальний ступінь) = 4  -> у вузла до 4 дітей, тобто до 3 ключів;
    мінімальний ступінь          = 2  -> у внутрішнього вузла (не кореня) хоча б 2 дітей, 1 ключ;
    максимальна глибина          = 3  -> корінь, проміжний рівень, листки.

Ключ — хеш імені (hash_fn.name_hash) без двох останніх цифр (довжини), тобто name_hash(name) // 100.
Довжина не впливає на порядок, тому дерево порівнює хеші без неї. Дані (ім'я і телефон) лежать ТІЛЬКИ в листках.
Внутрішні вузли зберігають лише ключі-роздільники, щоб знати, в яку дитину йти.
Листки з'єднані між собою (next), як сторінки: дійшовши до однієї, наступну беремо без повернення в корінь.
Імена з однаковими першими 10 літерами лежать під одним ключем і порівнюються посимвольно (alpha_key).
"""

from hash_fn import alpha_key, decode, name_hash

ORDER = 4                    # максимум дітей
MAX_KEYS = ORDER - 1         # максимум ключів у вузлі (3)
MIN_KEYS = 1                 # мінімум ключів у вузлі, крім кореня (2 дітей -> 1 ключ)
MAX_DEPTH = 3


class Leaf:
    def __init__(self):
        self.keys = []       # ключі (хеш без довжини), за зростанням
        self.records = []    # records[i] — список записів (ім'я, телефон) з ключем keys[i]
        self.next = None     # наступний листок праворуч
        self.parent = None

    is_leaf = True


class Inner:
    def __init__(self):
        self.keys = []       # роздільники: у children[i] всі ключі < keys[i], у children[i+1] — >= keys[i]
        self.children = []
        self.parent = None

    is_leaf = False


def child_index(node, key):
    """В яку дитину внутрішнього вузла йти за цим ключем."""
    i = 0
    while i < len(node.keys) and key >= node.keys[i]:
        i += 1
    return i


class BPlusTree:
    def __init__(self):
        self.root = Leaf()
        self.trace = []      # шлях останнього пошуку: які вузли довелося прочитати

    # ---------- допоміжне ----------

    def depth(self):
        d, node = 1, self.root
        while not node.is_leaf:
            node, d = node.children[0], d + 1
        return d

    def find_leaf(self, key):
        """Спуск від кореня до листка, де має лежати ключ. Запам'ятовуємо шлях (для показу)."""
        node = self.root
        self.trace = [node]
        while not node.is_leaf:
            node = node.children[child_index(node, key)]
            self.trace.append(node)
        return node

    def leftmost_leaf(self):
        node = self.root
        while not node.is_leaf:
            node = node.children[0]
        return node

    def __len__(self):
        return sum(len(r) for leaf in self.leaves() for r in leaf.records)

    def leaves(self):
        leaf = self.leftmost_leaf()
        while leaf:
            yield leaf
            leaf = leaf.next

    # ---------- пошук ----------

    def search(self, name):
        """Знайти людину за іменем. Повертає (список записів, листок-сторінка)."""
        key = name_hash(name) // 100  # без довжини
        leaf = self.find_leaf(key)
        if key in leaf.keys:
            found = [r for r in leaf.records[leaf.keys.index(key)] if alpha_key(r[0]) == alpha_key(name)]
            return found, leaf
        return [], leaf

    def greater(self, name, inclusive=False):
        """Усі, чиє ім'я за абеткою після заданого (inclusive=True — разом із ним).

        Спускаємось до листка один раз, а далі йдемо по сторінках праворуч через next.
        Ключ (хеш без довжини) не порушує порядок абетки, тому більший ключ = ім'я далі в абетці.
        """
        key = name_hash(name) // 100  # без довжини
        result = []
        leaf = self.find_leaf(key)
        while leaf:
            for k, recs in zip(leaf.keys, leaf.records):
                if k > key:
                    result.extend(recs)
                elif k == key:   # однаковий ключ (перші 10 літер): порівнюємо самі імена за абеткою
                    result.extend(r for r in recs if alpha_key(r[0]) > alpha_key(name)
                                  or (inclusive and alpha_key(r[0]) == alpha_key(name)))
            leaf = leaf.next
        return result

    def less(self, name, inclusive=False):
        """Усі, чиє ім'я за абеткою перед заданим. Йдемо з першої сторінки, поки ключі менші."""
        key = name_hash(name) // 100  # без довжини
        result = []
        for leaf in self.leaves():
            for k, recs in zip(leaf.keys, leaf.records):
                if k < key:
                    result.extend(recs)
                elif k == key:
                    result.extend(r for r in recs if alpha_key(r[0]) < alpha_key(name)
                                  or (inclusive and alpha_key(r[0]) == alpha_key(name)))
                else:
                    return result
        return result

    # ---------- вставка ----------

    def insert(self, name, phone):
        key = name_hash(name) // 100  # без довжини
        leaf = self.find_leaf(key)

        if key in leaf.keys:                       # такий ключ уже є — додаємо запис до нього (за абеткою)
            bucket = leaf.records[leaf.keys.index(key)]
            bucket.append((name, phone))
            bucket.sort(key=lambda r: alpha_key(r[0]))
            return

        i = 0
        while i < len(leaf.keys) and leaf.keys[i] < key:
            i += 1
        leaf.keys.insert(i, key)
        leaf.records.insert(i, [(name, phone)])

        if len(leaf.keys) <= MAX_KEYS:
            return
        if self._would_grow_too_deep():
            self._make_room(leaf, key)             # глибина вже 3: не ростемо, а зсуваємо ключі до вільного місця
        else:
            self._split_leaf(leaf)

    def _would_grow_too_deep(self):
        """Чи доведеться розщеплювати корінь на максимальній глибині (усі вузли на шляху повні)."""
        if self.depth() < MAX_DEPTH:
            return False
        return all(len(node.keys) == MAX_KEYS for node in self.trace[:-1])

    def _make_room(self, leaf, new_key):
        """Переповнений листок на шляху, де все повне. Шукаємо найближчий листок, у якого є вільне місце
        або батько якого ще може прийняти нову дитину, і зсуваємо туди по одному ключу через сусідів.
        Якщо такого листка немає, дерево глибини 3 справді заповнене (48 ключів)."""
        chain = list(self.leaves())
        pos = chain.index(leaf)

        def has_room(l):
            return len(l.keys) < MAX_KEYS or len(l.parent.children) < ORDER

        target = None
        for dist in range(1, len(chain)):
            for j in (pos + dist, pos - dist):
                if 0 <= j < len(chain) and has_room(chain[j]):
                    target = j
                    break
            if target is not None:
                break
        if target is None:
            # прибираємо щойно вставлений ключ і повідомляємо, що місця немає
            i = leaf.keys.index(new_key)
            del leaf.keys[i], leaf.records[i]
            raise OverflowError("Дерево заповнене: глибина 3, order 4 -> максимум 48 ключів")

        step = 1 if target > pos else -1
        for j in range(pos, target, step):
            cur, nxt = chain[j], chain[j + step]
            if step == 1:                          # найбільший ключ іде на початок правого сусіда
                nxt.keys.insert(0, cur.keys.pop())
                nxt.records.insert(0, cur.records.pop())
                self._set_separator(cur, nxt)
            else:                                  # найменший ключ іде в кінець лівого сусіда
                nxt.keys.append(cur.keys.pop(0))
                nxt.records.append(cur.records.pop(0))
                self._set_separator(nxt, cur)
        last = chain[target]
        if len(last.keys) > MAX_KEYS:              # місце було в батька, а не в листку — звичайне розщеплення
            self._split_leaf(last)

    def _set_separator(self, left, right):
        """Оновити роздільник між двома сусідніми листками. Він лежить у їхньому спільному предку."""
        a, b = left, right
        while a.parent is not b.parent:
            a, b = a.parent, b.parent
        parent = a.parent
        parent.keys[parent.children.index(a)] = right.keys[0]

    def _split_leaf(self, leaf):
        # 4 ключі -> лівий листок 2, правий 2; перший ключ правого копіюється вгору
        mid = len(leaf.keys) // 2
        right = Leaf()
        right.keys, leaf.keys = leaf.keys[mid:], leaf.keys[:mid]
        right.records, leaf.records = leaf.records[mid:], leaf.records[:mid]
        right.next, leaf.next = leaf.next, right
        self._insert_in_parent(leaf, right.keys[0], right)

    def _split_inner(self, node):
        # 4 ключі -> 2 ліворуч, 1 піднімається вгору (у вузлах він не дублюється), 1 праворуч
        mid = len(node.keys) // 2
        up_key = node.keys[mid]
        right = Inner()
        right.keys, node.keys = node.keys[mid + 1:], node.keys[:mid]
        right.children, node.children = node.children[mid + 1:], node.children[:mid + 1]
        for child in right.children:
            child.parent = right
        self._insert_in_parent(node, up_key, right)

    def _insert_in_parent(self, left, key, right):
        parent = left.parent
        if parent is None:                         # розщепився корінь — дерево росте на рівень
            root = Inner()
            root.keys, root.children = [key], [left, right]
            left.parent = right.parent = root
            self.root = root
            return
        i = parent.children.index(left)
        parent.keys.insert(i, key)
        parent.children.insert(i + 1, right)
        right.parent = parent
        if len(parent.keys) > MAX_KEYS:
            self._split_inner(parent)

    # ---------- видалення ----------

    def delete(self, name):
        """Видалити людину за іменем. Повертає True, якщо запис був."""
        key = name_hash(name) // 100  # без довжини
        leaf = self.find_leaf(key)
        if key not in leaf.keys:
            return False
        i = leaf.keys.index(key)
        before = len(leaf.records[i])
        leaf.records[i] = [r for r in leaf.records[i] if alpha_key(r[0]) != alpha_key(name)]
        if len(leaf.records[i]) == before:
            return False
        if leaf.records[i]:                        # під цим ключем ще хтось є — ключ лишається
            return True

        del leaf.keys[i], leaf.records[i]
        if leaf is not self.root and len(leaf.keys) < MIN_KEYS:
            self._fix_leaf(leaf)
        return True

    def _fix_leaf(self, leaf):
        parent = leaf.parent
        i = parent.children.index(leaf)
        left = parent.children[i - 1] if i > 0 else None
        right = parent.children[i + 1] if i + 1 < len(parent.children) else None

        if left and len(left.keys) > MIN_KEYS:     # позичаємо найбільший ключ у лівого сусіда
            leaf.keys.insert(0, left.keys.pop())
            leaf.records.insert(0, left.records.pop())
            parent.keys[i - 1] = leaf.keys[0]
        elif right and len(right.keys) > MIN_KEYS: # позичаємо найменший ключ у правого сусіда
            leaf.keys.append(right.keys.pop(0))
            leaf.records.append(right.records.pop(0))
            parent.keys[i] = right.keys[0]
        elif left:                                 # зливаємо з лівим сусідом
            left.keys += leaf.keys
            left.records += leaf.records
            left.next = leaf.next
            del parent.keys[i - 1], parent.children[i]
            self._fix_inner(parent)
        else:                                      # зливаємо з правим сусідом
            leaf.keys += right.keys
            leaf.records += right.records
            leaf.next = right.next
            del parent.keys[i], parent.children[i + 1]
            self._fix_inner(parent)

    def _fix_inner(self, node):
        if node is self.root:
            if not node.keys:                      # у кореня лишилась одна дитина — дерево нижчає
                self.root = node.children[0]
                self.root.parent = None
            return
        if len(node.keys) >= MIN_KEYS:
            return

        parent = node.parent
        i = parent.children.index(node)
        left = parent.children[i - 1] if i > 0 else None
        right = parent.children[i + 1] if i + 1 < len(parent.children) else None

        if left and len(left.keys) > MIN_KEYS:     # роздільник з батька опускається, ключ сусіда піднімається
            node.keys.insert(0, parent.keys[i - 1])
            parent.keys[i - 1] = left.keys.pop()
            child = left.children.pop()
            node.children.insert(0, child)
            child.parent = node
        elif right and len(right.keys) > MIN_KEYS:
            node.keys.append(parent.keys[i])
            parent.keys[i] = right.keys.pop(0)
            child = right.children.pop(0)
            node.children.append(child)
            child.parent = node
        elif left:                                 # зливаємо з лівим, роздільник батька опускається між ними
            left.keys += [parent.keys[i - 1]] + node.keys
            for child in node.children:
                child.parent = left
            left.children += node.children
            del parent.keys[i - 1], parent.children[i]
            self._fix_inner(parent)
        else:
            node.keys += [parent.keys[i]] + right.keys
            for child in right.children:
                child.parent = node
            node.children += right.children
            del parent.keys[i], parent.children[i + 1]
            self._fix_inner(parent)

    # ---------- показ ----------

    def show(self):
        """Дерево по рівнях. У листках — імена, у внутрішніх вузлах — перші літери ключа-роздільника."""
        level, nodes, lines = 1, [self.root], []
        while nodes:
            parts = []
            for node in nodes:
                if node.is_leaf:
                    parts.append("[" + ", ".join("/".join(r[0] for r in recs) for recs in node.records) + "]")
                else:
                    parts.append("(" + " | ".join(self._key_label(k) for k in node.keys) + ")")
            lines.append(f"Рівень {level}: " + "  ".join(parts))
            nodes = [] if nodes[0].is_leaf else [c for n in nodes for c in n.children]
            level += 1
        return "\n".join(lines)

    def _key_label(self, key):
        """Ключ-роздільник показуємо як літери, з яких він складений (хеш можна розкодувати назад)."""
        return decode(key)
