from __future__ import annotations

import json

from app.stress.models import StressReport, StressStatus


class StressReportGenerator:
    """Generates stress test reports in JSON and HTML formats."""

    def generate_json(self, report: StressReport) -> str:
        data = {
            "run_id": report.run_id,
            "started_at": report.started_at.isoformat(),
            "completed_at": report.completed_at.isoformat() if report.completed_at else None,
            "summary": {
                "total_scenarios": report.total_scenarios,
                "passed": report.passed_scenarios,
                "failed": report.failed_scenarios,
                "overall_success_rate": round(report.overall_success_rate, 4),
                "overall_error_rate": round(report.overall_error_rate, 4),
            },
            "reliability_score": report.reliability_score,
            "scenarios": [
                {
                    "id": r.scenario_id,
                    "type": r.scenario_type.value,
                    "status": r.status.value,
                    "total_tasks": r.total_tasks,
                    "completed_tasks": r.completed_tasks,
                    "failed_tasks": r.failed_tasks,
                    "error_rate": round(r.error_rate, 4),
                    "throughput_per_sec": round(r.throughput_per_sec, 2),
                    "latency": {
                        "p50": round(r.latency.p50, 1),
                        "p95": round(r.latency.p95, 1),
                        "p99": round(r.latency.p99, 1),
                        "avg": round(r.latency.avg_ms, 1),
                    },
                    "details": r.details,
                    "error": r.error,
                }
                for r in report.results
            ],
        }
        return json.dumps(data, indent=2)

    def generate_html(self, report: StressReport) -> str:
        score = report.reliability_score
        overall = score.get("overall_score", 0)
        grade = score.get("grade", "N/A")
        breakdown = score.get("breakdown", {})
        color = "#22c55e" if overall >= 80 else "#f59e0b" if overall >= 60 else "#ef4444"

        scenario_rows = ""
        for r in report.results:
            bg = "#f0fdf4" if r.status == StressStatus.COMPLETED else "#fef2f2"
            status_text = r.status.value.upper()
            scenario_rows += f"""
            <tr style="background:{bg}">
                <td>{r.scenario_id}</td>
                <td>{r.scenario_type.value}</td>
                <td style="font-weight:bold">{status_text}</td>
                <td>{r.total_tasks}</td>
                <td>{r.completed_tasks}</td>
                <td>{r.failed_tasks}</td>
                <td>{r.error_rate:.1%}</td>
                <td>{r.throughput_per_sec:.1f}/s</td>
                <td>{r.latency.p50:.0f}ms</td>
                <td>{r.latency.p95:.0f}ms</td>
                <td>{r.latency.p99:.0f}ms</td>
            </tr>"""

        score_cards = ""
        for key, val in breakdown.items():
            label = key.replace("_", " ").title()
            score_color = "#22c55e" if val >= 80 else "#f59e0b" if val >= 60 else "#ef4444"
            score_cards += f"""
            <div class="card">
                <h3>{label}</h3>
                <div class="value" style="color:{score_color}">{val:.0f}%</div>
            </div>"""

        return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Relay Reliability Report - {report.run_id}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f172a; color: #e2e8f0; padding: 2rem; }}
        .container {{ max-width: 1400px; margin: 0 auto; }}
        h1 {{ font-size: 2rem; margin-bottom: 0.5rem; }}
        .subtitle {{ color: #94a3b8; margin-bottom: 2rem; }}
        .hero {{ text-align: center; padding: 2rem; background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); border-radius: 16px; border: 1px solid #334155; margin-bottom: 2rem; }}
        .hero .score {{ font-size: 5rem; font-weight: 800; color: {color}; }}
        .hero .grade {{ font-size: 2rem; color: {color}; margin-top: 0.5rem; }}
        .hero .interpretation {{ color: #94a3b8; margin-top: 1rem; font-size: 1.1rem; }}
        .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem; margin-bottom: 2rem; }}
        .card {{ background: #1e293b; border-radius: 12px; padding: 1.5rem; border: 1px solid #334155; }}
        .card h3 {{ font-size: 0.8rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.5rem; }}
        .card .value {{ font-size: 1.8rem; font-weight: 700; }}
        .scores {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem; margin-bottom: 2rem; }}
        table {{ width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 12px; overflow: hidden; border: 1px solid #334155; margin-bottom: 2rem; }}
        th {{ background: #334155; padding: 0.75rem 1rem; text-align: left; font-size: 0.8rem; color: #94a3b8; text-transform: uppercase; }}
        td {{ padding: 0.75rem 1rem; border-top: 1px solid #334155; font-size: 0.9rem; }}
        h2 {{ font-size: 1.3rem; margin-bottom: 1rem; color: #f1f5f9; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Relay Reliability Report</h1>
        <p class="subtitle">Run: {report.run_id} | {report.started_at.strftime('%Y-%m-%d %H:%M:%S')}</p>

        <div class="hero">
            <div class="score">{overall:.0f}</div>
            <div class="grade">{grade}</div>
            <div class="interpretation">{score.get('interpretation', '')}</div>
        </div>

        <div class="scores">
            {score_cards}
        </div>

        <div class="summary">
            <div class="card">
                <h3>Scenarios</h3>
                <div class="value">{report.total_scenarios}</div>
            </div>
            <div class="card">
                <h3>Passed</h3>
                <div class="value" style="color:#22c55e">{report.passed_scenarios}</div>
            </div>
            <div class="card">
                <h3>Failed</h3>
                <div class="value" style="color:#ef4444">{report.failed_scenarios}</div>
            </div>
            <div class="card">
                <h3>Success Rate</h3>
                <div class="value">{report.overall_success_rate:.1%}</div>
            </div>
        </div>

        <h2>Scenario Results</h2>
        <table>
            <thead><tr>
                <th>Scenario</th><th>Type</th><th>Status</th><th>Tasks</th>
                <th>Done</th><th>Failed</th><th>Error %</th><th>Throughput</th>
                <th>p50</th><th>p95</th><th>p99</th>
            </tr></thead>
            <tbody>{scenario_rows}</tbody>
        </table>
    </div>
</body>
</html>"""
