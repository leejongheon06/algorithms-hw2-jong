import unittest

from experiments.probe_experiment import (
    measure_probe_averages,
    run_experiment,
)
from src.hash_table import HashTable


class ProbeExperimentTests(unittest.TestCase):
    def test_probe_averages_count_actual_chain_comparisons(self):
        table = HashTable(capacity=8, max_load=None)
        for key in ("a", "i", "q"):
            table.put(key, key)

        successful_average, unsuccessful_average = measure_probe_averages(
            table,
            ("a", "i", "q"),
            ("y", "!"),
        )

        self.assertEqual(successful_average, 2)
        self.assertEqual(unsuccessful_average, 3)

    def test_experiment_is_reproducible_and_reports_actual_load_factor(self):
        load_factors = (0.5, 1.0, 2.0)
        first_run = run_experiment(
            capacity=53,
            load_factors=load_factors,
            seed=12345,
        )
        second_run = run_experiment(
            capacity=53,
            load_factors=load_factors,
            seed=12345,
        )

        self.assertEqual(first_run, second_run)
        self.assertEqual(len(first_run), len(load_factors))
        for result in first_run:
            with self.subTest(target=result.target_load_factor):
                self.assertEqual(
                    result.actual_load_factor,
                    result.entry_count / 53,
                )
                self.assertEqual(
                    result.successful_theory,
                    1 + result.actual_load_factor / 2,
                )
                self.assertEqual(
                    result.unsuccessful_theory,
                    result.actual_load_factor,
                )


if __name__ == "__main__":
    unittest.main()
