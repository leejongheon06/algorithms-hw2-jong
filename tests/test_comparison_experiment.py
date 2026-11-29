import unittest

from experiments.comparison_experiment import run_comparison


class ComparisonExperimentTests(unittest.TestCase):
    def test_comparison_is_reproducible_and_reports_theory_separately(self):
        load_factors = (0.1, 0.5, 0.9)
        first_run = run_comparison(
            capacity=53,
            load_factors=load_factors,
            seed=2026,
        )
        second_run = run_comparison(
            capacity=53,
            load_factors=load_factors,
            seed=2026,
        )

        self.assertEqual(first_run, second_run)
        self.assertEqual(len(first_run), len(load_factors))
        for result in first_run:
            alpha = result.actual_load_factor
            with self.subTest(target=result.target_load_factor):
                self.assertEqual(result.chaining_success_theory, 1 + alpha / 2)
                self.assertEqual(result.chaining_failure_theory, alpha)
                self.assertEqual(
                    result.linear_success_theory,
                    (1 + 1 / (1 - alpha)) / 2,
                )
                self.assertEqual(
                    result.linear_failure_theory,
                    (1 + 1 / (1 - alpha) ** 2) / 2,
                )
                self.assertEqual(result.entry_count, round(53 * result.target_load_factor))


if __name__ == "__main__":
    unittest.main()
