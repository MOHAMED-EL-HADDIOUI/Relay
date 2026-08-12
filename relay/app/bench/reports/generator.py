from __future__ import annotations

import csv
import io
import json
from typing import Any

from app.bench.models import BenchmarkResult, BenchmarkRun


class ReportGenerator:
    """Generates benchmark reports in multiple formats."""

    def generate_json(self, result: BenchmarkResult, run: BenchmarkRun | None = None) -> str:
        data = {
            "run_id": result.run_id,
            "status": result.status.value,
            "started_at": result.started_at.isoformat(),
            "completed_at": result.completed_at.isoformat() if result.completed_at else None,
            "summary": {
                "total_scenarios": result.total_scenarios,
                "passed": result.passed_scenarios,
                "failed": result.failed_scenarios,
                "accuracy": round(result.accuracy, 4),
                "avg_score": round(result.avg_score, 4),
                "avg_latency_ms": round(result.avg_latency_ms, 1),
                "total_tokens": result.total_tokens,
                "total_cost_usd": round(result.total_cost_usd, 6),
            },
            "category_breakdown": self._category_breakdown(result),
            "scenarios": [
                {
                    "id": r.scenario_id,
                    "category": r.category,
                    "passed": r.passed,
                    "score": round(r.score, 4),
                    "duration_ms": round(r.duration_ms, 1),
                    "latency_ms": round(r.latency_ms, 1),
                    "token_usage": r.token_usage,
                    "cost_usd": round(r.cost_usd, 6),
                    "error": r.error,
                    "metrics": {k: round(v, 4) for k, v in r.metrics.items()},
                }
                for r in result.scenario_results
            ],
        }
        if run:
            data["run_name"] = run.name
            data["run_description"] = run.description
        return json.dumps(data, indent=2)

    def generate_markdown(self, result: BenchmarkResult, run: BenchmarkRun | None = None) -> str:
        lines = []
        lines.append(f"# RelayBench Report: {run.name if run else result.run_id}")
        lines.append("")
        if run and run.description:
            lines.append(f"*{run.description}*")
            lines.append("")
        lines.append(f"**Run ID:** `{result.run_id}`")
        lines.append(f"**Status:** {result.status.value}")
        lines.append(f"**Started:** {result.started_at.isoformat()}")
        if result.completed_at:
            lines.append(f"**Completed:** {result.completed_at.isoformat()}")
        lines.append("")

        lines.append("## Summary")
        lines.append("")
        lines.append("| Metric | Value |")
        lines.append("|--------|-------|")
        lines.append(f"| Total Scenarios | {result.total_scenarios} |")
        lines.append(f"| Passed | {result.passed_scenarios} |")
        lines.append(f"| Failed | {result.failed_scenarios} |")
        lines.append(f"| **Accuracy** | **{result.accuracy:.1%}** |")
        lines.append(f"| Avg Score | {result.avg_score:.4f} |")
        lines.append(f"| Avg Latency | {result.avg_latency_ms:.0f}ms |")
        lines.append(f"| Total Tokens | {result.total_tokens:,} |")
        lines.append(f"| Total Cost | ${result.total_cost_usd:.4f} |")
        lines.append("")

        breakdown = self._category_breakdown(result)
        if breakdown:
            lines.append("## Category Breakdown")
            lines.append("")
            lines.append("| Category | Passed | Total | Accuracy | Avg Score |")
            lines.append("|----------|--------|-------|----------|-----------|")
            for cat, stats in sorted(breakdown.items()):
                acc = stats["passed"] / stats["total"] if stats["total"] > 0 else 0
                lines.append(f"| {cat} | {stats['passed']} | {stats['total']} | {acc:.1%} | {stats['avg_score']:.4f} |")
            lines.append("")

        lines.append("## Scenario Results")
        lines.append("")
        lines.append("| Scenario | Category | Status | Score | Latency |")
        lines.append("|----------|----------|--------|-------|---------|")
        for r in result.scenario_results:
            status = "PASS" if r.passed else "FAIL"
            lines.append(f"| {r.scenario_id} | {r.category} | {status} | {r.score:.4f} | {r.latency_ms:.0f}ms |")
        lines.append("")

        failures = [r for r in result.scenario_results if not r.passed]
        if failures:
            lines.append("## Failures")
            lines.append("")
            for r in failures:
                lines.append(f"### {r.scenario_id}")
                lines.append(f"- **Category:** {r.category}")
                lines.append(f"- **Error:** {r.error or 'Assertion failed'}")
                lines.append(f"- **Metrics:** {r.metrics}")
                lines.append("")

        return "\n".join(lines)

    def generate_csv(self, result: BenchmarkResult) -> str:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "scenario_id",
                "category",
                "passed",
                "score",
                "duration_ms",
                "latency_ms",
                "token_usage",
                "cost_usd",
                "error",
            ]
        )
        for r in result.scenario_results:
            writer.writerow(
                [
                    r.scenario_id,
                    r.category,
                    r.passed,
                    round(r.score, 4),
                    round(r.duration_ms, 1),
                    round(r.latency_ms, 1),
                    r.token_usage,
                    round(r.cost_usd, 6),
                    r.error or "",
                ]
            )
        return output.getvalue()

    def generate_html(self, result: BenchmarkResult, run: BenchmarkRun | None = None) -> str:
        accuracy_pct = result.accuracy * 100
        color = "#22c55e" if accuracy_pct >= 80 else "#f59e0b" if accuracy_pct >= 60 else "#ef4444"
        breakdown = self._category_breakdown(result)

        category_rows = ""
        for cat, stats in sorted(breakdown.items()):
            acc = (stats["passed"] / stats["total"] * 100) if stats["total"] > 0 else 0
            category_rows += f"""
            <tr>
                <td>{cat}</td>
                <td>{stats["passed"]}/{stats["total"]}</td>
                <td>{acc:.1f}%</td>
                <td>{stats["avg_score"]:.4f}</td>
            </tr>"""

        scenario_rows = ""
        for r in result.scenario_results:
            bg = "#f0fdf4" if r.passed else "#fef2f2"
            status = "PASS" if r.passed else "FAIL"
            scenario_rows += f"""
            <tr style="background:{bg}">
                <td>{r.scenario_id}</td>
                <td>{r.category}</td>
                <td style="font-weight:bold">{status}</td>
                <td>{r.score:.4f}</td>
                <td>{r.latency_ms:.0f}ms</td>
                <td>{r.error or ""}</td>
            </tr>"""

        return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>RelayBench Report - {result.run_id}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f8fafc; color: #1e293b; padding: 2rem; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        h1 {{ font-size: 2rem; margin-bottom: 0.5rem; }}
        .subtitle {{ color: #64748b; margin-bottom: 2rem; }}
        .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 2rem; }}
        .card {{ background: white; border-radius: 12px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
        .card h3 {{ font-size: 0.875rem; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.5rem; }}
        .card .value {{ font-size: 2rem; font-weight: 700; }}
        .card .value.accent {{ color: {color}; }}
        table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.1); margin-bottom: 2rem; }}
        th {{ background: #f1f5f9; padding: 0.75rem 1rem; text-align: left; font-size: 0.875rem; color: #475569; }}
        td {{ padding: 0.75rem 1rem; border-top: 1px solid #e2e8f0; }}
        h2 {{ font-size: 1.5rem; margin-bottom: 1rem; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>RelayBench Report</h1>
        <p class="subtitle">Run: {result.run_id} | {result.started_at.strftime("%Y-%m-%d %H:%M:%S")}</p>

        <div class="summary">
            <div class="card">
                <h3>Accuracy</h3>
                <div class="value accent">{accuracy_pct:.1f}%</div>
            </div>
            <div class="card">
                <h3>Scenarios</h3>
                <div class="value">{result.total_scenarios}</div>
            </div>
            <div class="card">
                <h3>Avg Latency</h3>
                <div class="value">{result.avg_latency_ms:.0f}ms</div>
            </div>
            <div class="card">
                <h3>Total Tokens</h3>
                <div class="value">{result.total_tokens:,}</div>
            </div>
            <div class="card">
                <h3>Total Cost</h3>
                <div class="value">${result.total_cost_usd:.4f}</div>
            </div>
        </div>

        <h2>Category Breakdown</h2>
        <table>
            <thead><tr><th>Category</th><th>Passed</th><th>Accuracy</th><th>Avg Score</th></tr></thead>
            <tbody>{category_rows}</tbody>
        </table>

        <h2>Scenario Results</h2>
        <table>
            <thead><tr><th>Scenario</th><th>Category</th><th>Status</th><th>Score</th><th>Latency</th><th>Error</th></tr></thead>
            <tbody>{scenario_rows}</tbody>
        </table>
    </div>
</body>
</html>"""

    def _category_breakdown(self, result: BenchmarkResult) -> dict[str, dict[str, Any]]:
        breakdown: dict[str, dict[str, Any]] = {}
        for r in result.scenario_results:
            if r.category not in breakdown:
                breakdown[r.category] = {"passed": 0, "total": 0, "scores": []}
            breakdown[r.category]["total"] += 1
            if r.passed:
                breakdown[r.category]["passed"] += 1
            breakdown[r.category]["scores"].append(r.score)
        for stats in breakdown.values():
            scores = stats.pop("scores")
            stats["avg_score"] = sum(scores) / len(scores) if scores else 0.0
        return breakdown
