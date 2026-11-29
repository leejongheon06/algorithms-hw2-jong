"""Measure separate-chaining probe counts across hash-table load factors."""

import csv
import math
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.hash_table import HashTable


TABLE_CAPACITY = 4093
RANDOM_SEED = 2026
LOAD_FACTORS = tuple(step / 4 for step in range(1, 17))
RESULTS_CSV = Path(__file__).resolve().parent / "results.csv"
RESULTS_SVG = Path(__file__).resolve().parent / "results.svg"


@dataclass(frozen=True)
class ExperimentResult:
    target_load_factor: float
    actual_load_factor: float
    entry_count: int
    successful_average: float
    successful_theory: float
    unsuccessful_average: float
    unsuccessful_theory: float


def measure_probe_averages(
    table: HashTable,
    successful_keys: Sequence[str],
    unsuccessful_keys: Sequence[str],
) -> tuple[float, float]:
    """Return mean node comparisons for stored and absent keys."""
    if not successful_keys or not unsuccessful_keys:
        raise ValueError("successful and unsuccessful probes must not be empty")

    successful_comparisons = 0
    for key in successful_keys:
        value, comparisons = table.find(key)
        if value is None:
            raise ValueError(f"successful probe key is not stored: {key!r}")
        successful_comparisons += comparisons

    unsuccessful_comparisons = 0
    for key in unsuccessful_keys:
        value, comparisons = table.find(key)
        if value is not None:
            raise ValueError(f"unsuccessful probe key is stored: {key!r}")
        unsuccessful_comparisons += comparisons

    return (
        successful_comparisons / len(successful_keys),
        unsuccessful_comparisons / len(unsuccessful_keys),
    )


def run_experiment(
    capacity: int = TABLE_CAPACITY,
    load_factors: Sequence[float] = LOAD_FACTORS,
    seed: int = RANDOM_SEED,
) -> list[ExperimentResult]:
    """Run reproducible trials; the defaults match the assignment settings."""
    HashTable(capacity=capacity, max_load=None)
    if not load_factors:
        raise ValueError("at least one load factor is required")
    if any(not math.isfinite(alpha) or alpha <= 0 for alpha in load_factors):
        raise ValueError("load factors must be finite and positive")

    entry_counts = [
        max(1, round(capacity * alpha))
        for alpha in load_factors
    ]
    max_entry_count = max(entry_counts)

    key_rng = random.Random(seed)
    keys = [
        f"https://example.com/item/{index}/{key_rng.getrandbits(128):032x}"
        for index in range(max_entry_count)
    ]
    miss_rng = random.Random(seed ^ 0x5EED)
    missing_keys = [
        f"https://example.com/missing/{index}/{miss_rng.getrandbits(128):032x}"
        for index in range(max_entry_count)
    ]

    results = []
    for target_alpha, entry_count in zip(load_factors, entry_counts):
        table = HashTable(capacity=capacity, max_load=None)
        for index, key in enumerate(keys[:entry_count]):
            table.put(key, index)

        successful_average, unsuccessful_average = measure_probe_averages(
            table,
            keys[:entry_count],
            missing_keys[:entry_count],
        )
        actual_alpha = len(table) / table.capacity
        results.append(
            ExperimentResult(
                target_load_factor=target_alpha,
                actual_load_factor=actual_alpha,
                entry_count=len(table),
                successful_average=successful_average,
                successful_theory=1 + actual_alpha / 2,
                unsuccessful_average=unsuccessful_average,
                unsuccessful_theory=actual_alpha,
            )
        )
    return results


def write_results_csv(
    results: Sequence[ExperimentResult],
    path: Path = RESULTS_CSV,
) -> None:
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(
            (
                "target_load_factor",
                "actual_load_factor",
                "entry_count",
                "successful_average",
                "successful_theory",
                "unsuccessful_average",
                "unsuccessful_theory",
            )
        )
        for result in results:
            writer.writerow(
                (
                    result.target_load_factor,
                    result.actual_load_factor,
                    result.entry_count,
                    result.successful_average,
                    result.successful_theory,
                    result.unsuccessful_average,
                    result.unsuccessful_theory,
                )
            )


def _render_chart(
    results: Sequence[ExperimentResult],
    title: str,
    average_attribute: str,
    theory_attribute: str,
    top: int,
) -> list[str]:
    left, right = 95, 950
    chart_top, chart_bottom = top + 45, top + 300
    values = [
        getattr(result, attribute)
        for result in results
        for attribute in (average_attribute, theory_attribute)
    ]
    max_value = max(values)
    y_max = max(1, math.ceil(max_value * 1.1))
    min_alpha = min(result.target_load_factor for result in results)
    max_alpha = max(result.target_load_factor for result in results)

    def x_position(alpha: float) -> float:
        if min_alpha == max_alpha:
            return (left + right) / 2
        return left + (alpha - min_alpha) * (right - left) / (max_alpha - min_alpha)

    def y_position(value: float) -> float:
        return chart_bottom - value * (chart_bottom - chart_top) / y_max

    lines = [
        f'<text x="{left}" y="{top + 20}" class="title">{title}</text>',
    ]
    for tick in range(y_max + 1):
        y = y_position(tick)
        lines.extend(
            (
                f'<line x1="{left}" y1="{y:.2f}" x2="{right}" y2="{y:.2f}" '
                'class="grid"/>',
                f'<text x="{left - 12}" y="{y + 4:.2f}" '
                f'class="tick" text-anchor="end">{tick}</text>',
            )
        )
    lines.extend(
        (
            f'<line x1="{left}" y1="{chart_top}" x2="{left}" '
            f'y2="{chart_bottom}" class="axis"/>',
            f'<line x1="{left}" y1="{chart_bottom}" x2="{right}" '
            f'y2="{chart_bottom}" class="axis"/>',
            f'<text x="24" y="{(chart_top + chart_bottom) / 2:.2f}" '
            'class="axis-label" text-anchor="middle" '
            f'transform="rotate(-90 24 {(chart_top + chart_bottom) / 2:.2f})">'
            'Average node comparisons</text>',
            f'<text x="{(left + right) / 2:.2f}" y="{chart_bottom + 34}" '
            'class="axis-label" text-anchor="middle">Target load factor (alpha)</text>',
        )
    )
    for tick in range(2, 17, 2):
        alpha = tick / 4
        if min_alpha <= alpha <= max_alpha:
            x = x_position(alpha)
            lines.extend(
                (
                    f'<line x1="{x:.2f}" y1="{chart_bottom}" x2="{x:.2f}" '
                    f'y2="{chart_bottom + 5}" class="axis"/>',
                    f'<text x="{x:.2f}" y="{chart_bottom + 20}" '
                    f'class="tick" text-anchor="middle">{alpha:.1f}</text>',
                )
            )

    for attribute, color, label, dash_pattern, legend_x in (
        (average_attribute, "#1769aa", "Measured", "", right - 200),
        (theory_attribute, "#d1495b", "Theory", ' stroke-dasharray="6 4"', right - 100),
    ):
        points = " ".join(
            f"{x_position(result.target_load_factor):.2f},"
            f"{y_position(getattr(result, attribute)):.2f}"
            for result in results
        )
        lines.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" '
            f'stroke-width="2.5"{dash_pattern}/>'
        )
        for result in results:
            x = x_position(result.target_load_factor)
            y = y_position(getattr(result, attribute))
            lines.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.5" fill="{color}"/>'
            )
        lines.append(
            f'<line x1="{legend_x}" y1="{top + 18}" '
            f'x2="{legend_x + 25}" y2="{top + 18}" stroke="{color}" '
            f'stroke-width="2.5"{dash_pattern}/>'
        )
        lines.append(
            f'<text x="{legend_x + 32}" y="{top + 22}" '
            f'class="legend">{label}</text>'
        )
    return lines


def render_svg(results: Sequence[ExperimentResult]) -> str:
    if not results:
        raise ValueError("cannot render an empty experiment")
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="760" '
        'viewBox="0 0 1000 760">',
        "<style>",
        "text{font-family:Arial,sans-serif;fill:#222}",
        ".title{font-size:18px;font-weight:bold}",
        ".tick,.legend{font-size:12px}",
        ".axis-label{font-size:13px}",
        ".grid{stroke:#ddd;stroke-width:1}",
        ".axis{stroke:#333;stroke-width:1.2}",
        "</style>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="500" y="30" class="title" text-anchor="middle">'
        "Hash-table probe counts vs. load factor</text>",
    ]
    lines.extend(
        _render_chart(
            results,
            "Successful searches: expected 1 + alpha / 2",
            "successful_average",
            "successful_theory",
            55,
        )
    )
    lines.extend(
        _render_chart(
            results,
            "Unsuccessful searches: expected alpha",
            "unsuccessful_average",
            "unsuccessful_theory",
            410,
        )
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def print_results(results: Sequence[ExperimentResult]) -> None:
    print(
        "target α | actual α | entries | successful (measured / theory) "
        "| unsuccessful (measured / theory)"
    )
    for result in results:
        print(
            f"{result.target_load_factor:8.2f} | "
            f"{result.actual_load_factor:8.4f} | "
            f"{result.entry_count:7d} | "
            f"{result.successful_average:8.4f} / "
            f"{result.successful_theory:8.4f} | "
            f"{result.unsuccessful_average:10.4f} / "
            f"{result.unsuccessful_theory:8.4f}"
        )


def main() -> None:
    results = run_experiment()
    write_results_csv(results)
    RESULTS_SVG.write_text(render_svg(results), encoding="utf-8")
    print(f"Random seed: {RANDOM_SEED}; table capacity: {TABLE_CAPACITY}")
    print_results(results)
    print(f"CSV saved to {RESULTS_CSV}")
    print(f"SVG saved to {RESULTS_SVG}")


if __name__ == "__main__":
    main()
