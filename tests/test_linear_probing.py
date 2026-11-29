import unittest

from src.hash_table import HashTable
from src.linear_probing import LinearProbingHashTable
from src.shortener import Shortener


class LinearProbingHashTableTests(unittest.TestCase):
    def test_common_hash_table_interface(self):
        table = LinearProbingHashTable()

        self.assertEqual(len(table), 0)
        self.assertEqual(table.load_factor, 0)
        self.assertIsNone(table.get("missing"))
        self.assertEqual(table.find("missing"), (None, 1))
        self.assertNotIn("missing", table)

        table.put("first", "value")
        self.assertEqual(table.get("first"), "value")
        self.assertIn("first", table)
        self.assertEqual(len(table), 1)

    def test_collision_uses_next_slot_and_counts_each_inspected_slot(self):
        table = LinearProbingHashTable(capacity=11, max_load=None)
        home_index = 4
        keys = [
            f"collision-{index}"
            for index in range(100)
            if table.hash_key(f"collision-{index}") == home_index
        ][:3]
        self.assertEqual(len(keys), 3)

        for key in keys:
            table.put(key, key)

        for expected_probes, key in enumerate(keys, start=1):
            with self.subTest(key=key):
                self.assertEqual(table.find(key), (key, expected_probes))

    def test_wraparound_and_failed_search_count_the_empty_slot(self):
        table = LinearProbingHashTable(capacity=8, max_load=None)
        keys = [
            f"wrap-{index}"
            for index in range(100)
            if table.hash_key(f"wrap-{index}") == 7
        ][:2]
        missing_key = next(
            f"absent-{index}"
            for index in range(100)
            if table.hash_key(f"absent-{index}") == 7
        )

        for key in keys:
            table.put(key, key)

        self.assertEqual(table.find(keys[0]), (keys[0], 1))
        self.assertEqual(table.find(keys[1]), (keys[1], 2))
        self.assertEqual(table.probe_sequence(keys[1]), [7, 0])
        self.assertEqual(table.find(missing_key), (None, 3))

    def test_failed_search_cost_differs_from_chaining(self):
        chaining = HashTable(capacity=8, max_load=None)
        linear = LinearProbingHashTable(capacity=8, max_load=None)
        keys = [
            f"collision-{index}"
            for index in range(100)
            if linear.hash_key(f"collision-{index}") == 7
        ][:3]
        missing_key = next(
            f"absent-{index}"
            for index in range(100)
            if linear.hash_key(f"absent-{index}") == 7
        )
        for key in keys:
            chaining.put(key, key)
            linear.put(key, key)

        self.assertEqual(chaining.find(missing_key), (None, 3))
        self.assertEqual(linear.find(missing_key), (None, 4))

    def test_replacing_a_key_does_not_increase_length(self):
        table = LinearProbingHashTable()
        table.put("same", "old")
        table.put("same", "new")

        self.assertEqual(table.get("same"), "new")
        self.assertEqual(len(table), 1)

    def test_none_values_remain_present(self):
        table = LinearProbingHashTable()
        table.put("none", None)

        self.assertIn("none", table)
        self.assertEqual(len(table), 1)
        self.assertEqual(table.find("none"), (None, 1))

    def test_resize_preserves_entries_and_keys(self):
        table = LinearProbingHashTable(capacity=4, max_load=0.75)
        for key in ("first", "second", "third"):
            table.put(key, f"value-{key}")

        self.assertEqual(table.capacity, 4)
        table.put("fourth", "value-fourth")

        self.assertEqual(table.capacity, 8)
        self.assertEqual(len(table), 4)
        for key in ("first", "second", "third", "fourth"):
            self.assertEqual(table.get(key), f"value-{key}")

    def test_max_load_none_disables_resize_and_full_table_fails_safely(self):
        table = LinearProbingHashTable(capacity=3, max_load=None)
        for key in ("one", "two", "three"):
            table.put(key, key)

        self.assertEqual(table.capacity, 3)
        self.assertEqual(table.load_factor, 1)
        self.assertEqual(table.find("missing"), (None, 3))
        self.assertNotIn("missing", table)
        with self.assertRaises(OverflowError):
            table.put("four", "four")

    def test_full_table_with_automatic_growth_resizes_before_insert(self):
        table = LinearProbingHashTable(capacity=2, max_load=1)
        table.put("first", 1)
        table.put("second", 2)
        table.put("third", 3)

        self.assertEqual(table.capacity, 4)
        self.assertEqual(len(table), 3)
        self.assertEqual(table.get("first"), 1)
        self.assertEqual(table.get("second"), 2)
        self.assertEqual(table.get("third"), 3)

    def test_horner_hash_and_steps_match_chaining_table(self):
        table = LinearProbingHashTable(capacity=97, max_load=None)

        self.assertEqual(table.hash_key("ab"), (ord("a") * 31 + ord("b")) % 97)
        self.assertEqual(
            table.hash_steps("ab"),
            [
                ("a", 0, ord("a") % 97),
                ("b", ord("a") % 97, (ord("a") * 31 + ord("b")) % 97),
            ],
        )

    def test_rejects_bad_capacity_and_non_string_keys(self):
        for capacity in (0, -1):
            with self.subTest(capacity=capacity):
                with self.assertRaises(ValueError):
                    LinearProbingHashTable(capacity=capacity)
        with self.assertRaises(TypeError):
            LinearProbingHashTable(capacity=True)

        table = LinearProbingHashTable()
        with self.assertRaises(TypeError):
            table.put(1, "value")
        with self.assertRaises(TypeError):
            table.get(1)
        with self.assertRaises(TypeError):
            1 in table


class LinearProbingShortenerTests(unittest.TestCase):
    def test_both_table_methods_preserve_shortener_behavior(self):
        for method in ("chaining", "linear"):
            with self.subTest(method=method):
                shortener = Shortener(method=method)
                first_url = "https://example.com/first"
                second_url = "https://example.com/second"

                self.assertEqual(shortener.shorten(first_url), "0")
                self.assertEqual(shortener.shorten(first_url), "0")
                self.assertEqual(shortener.shorten(second_url), "1")
                self.assertEqual(shortener.expand("0"), first_url)
                self.assertEqual(shortener.expand("1"), second_url)
                with self.assertRaises(KeyError):
                    shortener.expand("missing")

    def test_unknown_hash_table_method_is_rejected(self):
        with self.assertRaises(ValueError):
            Shortener(method="unknown")


if __name__ == "__main__":
    unittest.main()
