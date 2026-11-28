import unittest

from src.hash_table import HashTable


class HashTableTests(unittest.TestCase):
    def test_empty_table_and_missing_key(self):
        table = HashTable()

        self.assertEqual(len(table), 0)
        self.assertEqual(table.load_factor, 0)
        self.assertIsNone(table.get("missing"))
        self.assertEqual(table.find("missing"), (None, 0))
        self.assertNotIn("missing", table)

    def test_put_get_contains_and_length(self):
        table = HashTable()

        table.put("first", "value")
        self.assertEqual(table.get("first"), "value")
        self.assertIn("first", table)
        self.assertEqual(len(table), 1)

    def test_replacing_value_does_not_increase_length(self):
        table = HashTable()
        table.put("key", "old")
        table.put("key", "new")

        self.assertEqual(table.get("key"), "new")
        self.assertEqual(len(table), 1)

    def test_collision_chain_lookup_and_comparison_counts(self):
        table = HashTable(capacity=8, max_load=None)
        # These single-character keys have the same Horner index at capacity 8.
        for key in ("a", "i", "q"):
            table.put(key, f"value-{key}")

        comparison_counts = []
        for key in ("a", "i", "q"):
            value, comparisons = table.find(key)
            self.assertEqual(value, f"value-{key}")
            comparison_counts.append(comparisons)

        self.assertEqual(sum(comparison_counts), 6)
        self.assertEqual(table.find("y"), (None, 3))

    def test_load_factor_and_resize_above_threshold(self):
        table = HashTable(capacity=4, max_load=0.75)
        for key in ("a", "b", "c"):
            table.put(key, key)

        self.assertEqual(table.load_factor, 0.75)
        table.put("d", "d")

        self.assertEqual(table.load_factor, 0.5)
        self.assertEqual(len(table), 4)
        for key in ("a", "b", "c", "d"):
            self.assertEqual(table.get(key), key)

    def test_max_load_none_disables_resize(self):
        table = HashTable(capacity=4, max_load=None)
        for key in ("a", "b", "c", "d", "e"):
            table.put(key, key)

        self.assertEqual(len(table), 5)
        self.assertEqual(table.load_factor, 1.25)
        for key in ("a", "b", "c", "d", "e"):
            self.assertEqual(table.get(key), key)

    def test_rejects_non_positive_capacity(self):
        for capacity in (0, -1):
            with self.subTest(capacity=capacity):
                with self.assertRaises(ValueError):
                    HashTable(capacity=capacity)

    def test_rejects_non_string_keys(self):
        table = HashTable()

        with self.assertRaises(TypeError):
            table.put(1, "value")
        with self.assertRaises(TypeError):
            table.get(1)
        with self.assertRaises(TypeError):
            1 in table

    def test_horner_hash_multiple_characters(self):
        table = HashTable(capacity=97, max_load=None)
        table.put("ab", "value")

        self.assertEqual(table.find("ab"), ("value", 1))
        self.assertEqual(table.find("b"), (None, 1))
        self.assertEqual(table.find("ba"), (None, 0))

    def test_rejects_non_integer_capacity(self):
        for capacity in (1.5, "8"):
            with self.subTest(capacity=capacity):
                with self.assertRaises((TypeError, ValueError)):
                    HashTable(capacity=capacity)

if __name__ == "__main__":
    unittest.main()
