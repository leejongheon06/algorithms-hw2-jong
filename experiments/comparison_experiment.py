"""Compare separate chaining and linear probing on identical URL keys."""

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

from experiments.probe_experiment import measure_probe_averages
from src.hash_table import HashTable
from src.linear_probing import LinearProbingHashTable


TABLE_CAPACITY = 4093
RANDOM_SEED = 2026
LOAD_FACTORS = tuple(step / 10 for step in range(1, 10))
RESULTS_CSV = Path(__file__).resolve().parent / "comparison.csv"
RESULTS_SVG = Path(__file__).resolve().parent / "comparison.svg"


@dataclass(frozen=True)
class ComparisonResult:
    target_load_factor: float
    actual_load_factor: float
    entry_count: int
    chaining_success_measured: float
    chaining_success_theory: float
    chaining_failure_measured: float
    chaining_failure_theory: float
    linear_success_measured: float
    linear_success_theory: float
    linear_failure_measured: float
    linear_failure_theory: float


def run_comparison(
    capacity: int = TABLE_CAPACITY,
    load_factors: Sequence[float] = LOAD_FACTORS,
    seed: int = RANDOM_SEED,
) -> list[ComparisonResult]:
    if not load_factors:
        raise ValueError("at least one load factor is required")
    if any(
        not math.isfinite(alpha) or alpha <= 0 or alpha >= 1
        for alpha in load_factors
    ):
        raise ValueError("load factors must be finite and between 0 and 1")

    entry_counts = [max(1, round(capacity * alpha)) for alpha in load_factors]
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
        chaining = HashTable(capacity=capacity, max_load=None)
        linear = LinearProbingHashTable(capacity=capacity, max_load=None)
        for index, key in enumerate(keys[:entry_count]):
            chaining.put(key, index)
            linear.put(key, index)

        successful_keys = keys[:entry_count]
        unsuccessful_keys = missing_keys[:entry_count]
        chaining_success, chaining_failure = measure_probe_averages(
            chaining,
            successful_keys,
            unsuccessful_keys,
        )
        linear_success, linear_failure = measure_probe_averages(
            linear,
            successful_keys,
            unsuccessful_keys,
        )

        actual_alpha = len(chaining) / chaining.capacity
        results.append(
            ComparisonResult(
                target_load_factor=target_alpha,
                actual_load_factor=actual_alpha,
                entry_count=len(chaining),
                chaining_success_measured=chaining_success,
                chaining_success_theory=1 + actual_alpha / 2,
                chaining_failure_measured=chaining_failure,
                chaining_failure_theory=actual_alpha,
                linear_success_measured=linear_success,
                linear_success_theory=(1 + 1 / (1 - actual_alpha)) / 2,
                linear_failure_measured=linear_failure,
                linear_failure_theory=(
                    1 + 1 / (1 - actual_alpha) ** 2
                )
                / 2,
            )
        )
    return results


def write_results_csv(
    results: Sequence[ComparisonResult],
    path: Path = RESULTS_CSV,
) -> None:
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(
            (
                "target_load_factor",
                "actual_load_factor",
                "entry_count",
                "chaining_success_measured",
                "chaining_success_theory",
                "chaining_failure_measured",
                "chaining_failure_theory",
                "linear_success_measured",
                "linear_success_theory",
                "linear_failure_measured",
                "linear_failure_theory",
            )
        )
        for result in results:
            writer.writerow(
                (
                    result.target_load_factor,
                    result.actual_load_factor,
                    result.entry_count,
                    result.chaining_success_measured,
                    result.chaining_success_theory,
                    result.chaining_failure_measured,
                    result.chaining_failure_theory,
                    result.linear_success_measured,
                    result.linear_success_theory,
                    result.linear_failure_measured,
                    result.linear_failure_theory,
                )
            )


def _render_chart(
    results: Sequence[ComparisonResult],
    title: str,
    series: Sequence[tuple[str, str, str, bool]],
    top: int,
) -> list[str]:
    left, right = 90, 950
    chart_top, chart_bottom = top + 65, top + 285
    max_value = max(
        getattr(result, attribute)
        for result in results
        for attribute, _, _, _ in series
    )
    y_max = max(1, math.ceil(max_value))
    tick_step = max(1, math.ceil(y_max / 6))
    min_alpha = min(result.target_load_factor for result in results)
    max_alpha = max(result.target_load_factor for result in results)

    def x_position(alpha: float) -> float:
        if min_alpha == max_alpha:
            return (left + right) / 2
        return left + (alpha - min_alpha) * (right - left) / (max_alpha - min_alpha)

    def y_position(value: float) -> float:
        return chart_bottom - value * (chart_bottom - chart_top) / y_max

    lines = [f'<text x="{left}" y="{top + 22}" class="title">{title}</text>']
    legend_columns = (right - 390, right - 190)
    for index, (attribute, color, label, theoretical) in enumerate(series):
        column = index % 2
        row = index // 2
        legend_x = legend_columns[column]
        legend_y = top + 20 + row * 22
        dash = ' stroke-dasharray="6 4"' if theoretical else ""
        lines.extend(
            (
                f'<line x1="{legend_x}" y1="{legend_y}" '
                f'x2="{legend_x + 24}" y2="{legend_y}" stroke="{color}" '
                f'stroke-width="2.5"{dash}/>',
                f'<text x="{legend_x + 30}" y="{legend_y + 4}" '
                f'class="legend">{label}</text>',
            )
        )

    for tick in range(0, y_max + 1, tick_step):
        y = y_position(tick)
        lines.extend(
            (
                f'<line x1="{left}" y1="{y:.2f}" x2="{right}" y2="{y:.2f}" '
                'class="grid"/>',
                f'<text x="{left - 10}" y="{y + 4:.2f}" '
                f'class="tick" text-anchor="end">{tick}</text>',
            )
        )
    if y_max % tick_step:
        y = y_position(y_max)
        lines.extend(
            (
                f'<line x1="{left}" y1="{y:.2f}" x2="{right}" y2="{y:.2f}" '
                'class="grid"/>',
                f'<text x="{left - 10}" y="{y + 4:.2f}" '
                f'class="tick" text-anchor="end">{y_max}</text>',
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
            'Average probes</text>',
            f'<text x="{(left + right) / 2:.2f}" y="{chart_bottom + 30}" '
            'class="axis-label" text-anchor="middle">Load factor (alpha)</text>',
        )
    )
    for result in results:
        x = x_position(result.target_load_factor)
        lines.extend(
            (
                f'<line x1="{x:.2f}" y1="{chart_bottom}" x2="{x:.2f}" '
                f'y2="{chart_bottom + 5}" class="axis"/>',
                f'<text x="{x:.2f}" y="{chart_bottom + 19}" '
                f'class="tick" text-anchor="middle">'
                f"{result.target_load_factor:.1f}</text>",
            )
        )

    for attribute, color, _, theoretical in series:
        points = " ".join(
            f"{x_position(result.target_load_factor):.2f},"
            f"{y_position(getattr(result, attribute)):.2f}"
            for result in results
        )
        dash = ' stroke-dasharray="6 4"' if theoretical else ""
        lines.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" '
            f'stroke-width="2.5"{dash}/>'
        )
        if not theoretical:
            for result in results:
                x = x_position(result.target_load_factor)
                y = y_position(getattr(result, attribute))
                lines.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="{color}"/>'
                )
    return lines


def render_svg(results: Sequence[ComparisonResult]) -> str:
    if not results:
        raise ValueError("cannot render an empty comparison")
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="780" '
        'viewBox="0 0 1000 780">',
        "<style>",
        "text{font-family:Arial,sans-serif;fill:#222}",
        ".title{font-size:17px;font-weight:bold}",
        ".tick,.legend{font-size:11px}",
        ".axis-label{font-size:13px}",
        ".grid{stroke:#ddd;stroke-width:1}",
        ".axis{stroke:#333;stroke-width:1.2}",
        "</style>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="500" y="30" class="title" text-anchor="middle">'
        "Chaining vs. linear probing</text>",
    ]
    lines.extend(
        _render_chart(
            results,
            "Successful searches",
            (
                ("chaining_success_measured", "#1769aa", "Chaining measured", False),
                ("chaining_success_theory", "#1769aa", "Chaining theory", True),
                ("linear_success_measured", "#e07a1f", "Linear measured", False),
                ("linear_success_theory", "#e07a1f", "Linear theory", True),
            ),
            48,
        )
    )
    lines.extend(
        _render_chart(
            results,
            "Unsuccessful searches",
            (
                ("chaining_failure_measured", "#1769aa", "Chaining measured", False),
                ("chaining_failure_theory", "#1769aa", "Chaining theory", True),
                ("linear_failure_measured", "#e07a1f", "Linear measured", False),
                ("linear_failure_theory", "#e07a1f", "Linear theory", True),
            ),
            405,
        )
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def print_results(results: Sequence[ComparisonResult]) -> None:
    print(
        "alpha | chain success measured/theory | chain failure measured/theory "
        "| linear success measured/theory | linear failure measured/theory"
    )
    for result in results:
        print(
            f"{result.actual_load_factor:5.3f} | "
            f"{result.chaining_success_measured:7.3f}/"
            f"{result.chaining_success_theory:7.3f} | "
            f"{result.chaining_failure_measured:7.3f}/"
            f"{result.chaining_failure_theory:7.3f} | "
            f"{result.linear_success_measured:7.3f}/"
            f"{result.linear_success_theory:7.3f} | "
            f"{result.linear_failure_measured:7.3f}/"
            f"{result.linear_failure_theory:7.3f}"
        )


def main() -> None:
    results = run_comparison()
    write_results_csv(results)
    RESULTS_SVG.write_text(render_svg(results), encoding="utf-8")
    print(f"Random seed: {RANDOM_SEED}; table capacity: {TABLE_CAPACITY}")
    print_results(results)
    print(f"Comparison CSV saved to {RESULTS_CSV}")
    print(f"Comparison SVG saved to {RESULTS_SVG}")


if __name__ == "__main__":
    main()
