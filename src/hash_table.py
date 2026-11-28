"""A string-keyed hash table using Horner hashing and separate chaining."""


class _Node:
    __slots__ = ("key", "value", "next")

    def __init__(self, key: str, value: object, next_node: "_Node | None" = None):
        self.key = key
        self.value = value
        self.next = next_node


class HashTable:
    def __init__(self, capacity: int = 8, max_load: float | None = 0.75):
        if isinstance(capacity, bool) or not isinstance(capacity, int):
            raise TypeError("capacity must be an integer")
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if max_load is not None:
            if isinstance(max_load, bool) or not isinstance(max_load, (int, float)):
                raise TypeError("max_load must be a positive number or None")
            if max_load <= 0:
                raise ValueError("max_load must be positive")

        self.capacity = capacity
        self.max_load = max_load
        self.buckets: list[_Node | None] = [None] * capacity
        self._size = 0

    @staticmethod
    def _validate_key(key: str) -> None:
        if not isinstance(key, str):
            raise TypeError("key must be a string")

    @staticmethod
    def _hash_at_capacity(key: str, capacity: int) -> int:
        value = 0
        for character in key:
            value = (value * 31 + ord(character)) % capacity
        return value

    def hash_key(self, key: str) -> int:
        """Return the bucket index for key using the current capacity."""
        self._validate_key(key)
        return self._hash_at_capacity(key, self.capacity)

    def hash_steps(self, key: str) -> list[tuple[str, int, int]]:
        """Return each Horner step as (character, value_before, value_after)."""
        self._validate_key(key)
        value = 0
        steps = []
        for character in key:
            previous = value
            value = (value * 31 + ord(character)) % self.capacity
            steps.append((character, previous, value))
        return steps

    def _find_node(self, key: str) -> tuple[_Node | None, int]:
        self._validate_key(key)
        node = self.buckets[self._hash_at_capacity(key, self.capacity)]
        comparisons = 0
        while node is not None:
            comparisons += 1
            if node.key == key:
                return node, comparisons
            node = node.next
        return None, comparisons

    def find(self, key: str) -> tuple[object | None, int]:
        """Return the value and number of chain nodes compared for key."""
        node, comparisons = self._find_node(key)
        return (None if node is None else node.value), comparisons

    def get(self, key: str) -> object | None:
        node, _ = self._find_node(key)
        return None if node is None else node.value

    def put(self, key: str, value: object) -> None:
        self._validate_key(key)
        index = self._hash_at_capacity(key, self.capacity)
        node = self.buckets[index]
        while node is not None:
            if node.key == key:
                node.value = value
                return
            node = node.next

        self.buckets[index] = _Node(key, value, self.buckets[index])
        self._size += 1
        if self.max_load is not None and self.load_factor > self.max_load:
            self._resize()

    def _resize(self) -> None:
        old_buckets = self.buckets
        self.capacity *= 2
        self.buckets = [None] * self.capacity
        for head in old_buckets:
            node = head
            while node is not None:
                next_node = node.next
                index = self._hash_at_capacity(node.key, self.capacity)
                node.next = self.buckets[index]
                self.buckets[index] = node
                node = next_node

    def __contains__(self, key: object) -> bool:
        node, _ = self._find_node(key)
        return node is not None

    def __len__(self) -> int:
        return self._size

    @property
    def load_factor(self) -> float:
        return self._size / self.capacity
