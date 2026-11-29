"""A string-keyed hash table using Horner hashing and linear probing."""


class _Entry:
    __slots__ = ("key", "value")

    def __init__(self, key: str, value: object):
        self.key = key
        self.value = value


class LinearProbingHashTable:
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
        self.slots: list[_Entry | None] = [None] * capacity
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
        """Return the initial slot index for key."""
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

    def _locate(self, key: str) -> tuple[_Entry | None, list[int]]:
        self._validate_key(key)
        index = self._hash_at_capacity(key, self.capacity)
        probes = []
        for _ in range(self.capacity):
            probes.append(index)
            entry = self.slots[index]
            if entry is None or entry.key == key:
                return entry, probes
            index = (index + 1) % self.capacity
        return None, probes

    def probe_sequence(self, key: str) -> list[int]:
        """Return slots inspected up to the key or the first empty slot."""
        _, probes = self._locate(key)
        return probes

    def find(self, key: str) -> tuple[object | None, int]:
        """Return the stored value and number of slots inspected."""
        entry, probes = self._locate(key)
        return (None if entry is None else entry.value), len(probes)

    def get(self, key: str) -> object | None:
        entry, _ = self._locate(key)
        return None if entry is None else entry.value

    def put(self, key: str, value: object) -> None:
        self._validate_key(key)
        entry, probes = self._locate(key)
        if entry is not None:
            entry.value = value
            return

        next_size = self._size + 1
        if self.max_load is None:
            if next_size > self.capacity:
                raise OverflowError("hash table is full")
        else:
            while (
                next_size > self.capacity
                or next_size / self.capacity > self.max_load
            ):
                self._resize()
            _, probes = self._locate(key)

        insert_index = probes[-1]
        if self.slots[insert_index] is not None:
            raise OverflowError("hash table is full")
        self.slots[insert_index] = _Entry(key, value)
        self._size += 1

    def _resize(self) -> None:
        old_slots = self.slots
        self.capacity *= 2
        self.slots = [None] * self.capacity
        for entry in old_slots:
            if entry is not None:
                start = self._hash_at_capacity(entry.key, self.capacity)
                for offset in range(self.capacity):
                    index = (start + offset) % self.capacity
                    if self.slots[index] is None:
                        self.slots[index] = entry
                        break

    def __contains__(self, key: object) -> bool:
        entry, _ = self._locate(key)
        return entry is not None

    def __len__(self) -> int:
        return self._size

    @property
    def load_factor(self) -> float:
        return self._size / self.capacity
