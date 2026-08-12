from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def build_context() -> dict:
    from app.agent.planner import PlannerAgent
    from app.agent.router import ToolRouter
    from app.memory.lifecycle import MemoryLifecycle
    from app.memory.shared_memory import SharedMemory
    from app.memory.vector_memory import VectorMemory
    from app.safety.approval import ApprovalManager
    from app.safety.permissions import PermissionChecker
    from app.tracing.logger import TraceStore

    trace_store = TraceStore()
    return {
        "planner": PlannerAgent(),
        "router": ToolRouter(),
        "permission_checker": PermissionChecker(),
        "approval_manager": ApprovalManager(trace_store),
        "shared_memory": SharedMemory(),
        "memory_lifecycle": MemoryLifecycle(VectorMemory()),
        "trace_store": trace_store,
    }


async def run_stress(args) -> None:
    from app.stress.models import StressConfig
    from app.stress.reports import StressReportGenerator
    from app.stress.runner import StressRunner

    context = build_context()
    config = StressConfig(
        timeout_seconds=args.timeout,
        enable_chaos=args.chaos,
    )
    runner = StressRunner(context, config)

    if args.scenarios:
        scenario_ids = args.scenarios.split(",")
        report = await runner.run_ids(scenario_ids)
    else:
        types = args.types.split(",") if args.types else None
        report = await runner.run_all(scenario_types=types)

    gen = StressReportGenerator()
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    if "json" in args.formats:
        path = output_dir / f"{report.run_id}.json"
        path.write_text(gen.generate_json(report))
        print(f"JSON: {path}")

    if "html" in args.formats:
        path = output_dir / f"{report.run_id}.html"
        path.write_text(gen.generate_html(report))
        print(f"HTML: {path}")

    score = report.reliability_score
    print(f"\n{'=' * 50}")
    print(f"Relay Reliability Score: {score.get('overall_score', 0):.0f}/100 ({score.get('grade', 'N/A')})")
    print(f"{'=' * 50}")
    print(f"Interpretation: {score.get('interpretation', '')}")
    print("\nBreakdown:")
    for k, v in score.get("breakdown", {}).items():
        print(f"  {k.replace('_', ' ').title():.<30} {v:.0f}%")

    print(
        f"\nScenarios: {report.total_scenarios} total, {report.passed_scenarios} passed, {report.failed_scenarios} failed"
    )
    print(f"Success Rate: {report.overall_success_rate:.1%}")

    if report.failed_scenarios > 0:
        print("\nFailed scenarios:")
        for r in report.results:
            if r.status.value != "completed":
                print(f"  - {r.scenario_id}: {r.error or r.status.value}")

    sys.exit(0 if report.failed_scenarios == 0 else 1)


def main():
    parser = argparse.ArgumentParser(
        prog="relaystress",
        description="Relay Reliability Suite - Stress & Chaos Testing",
    )
    parser.add_argument("--types", type=str, help="Comma-separated scenario types")
    parser.add_argument("--scenarios", type=str, help="Comma-separated scenario IDs")
    parser.add_argument("--output", type=str, default="./stress-results", help="Output directory")
    parser.add_argument("--formats", type=str, default="json,html", help="Output formats")
    parser.add_argument("--timeout", type=float, default=300.0, help="Timeout per scenario")
    parser.add_argument("--chaos", action="store_true", help="Enable chaos mode")
    args = parser.parse_args()
    asyncio.run(run_stress(args))


if __name__ == "__main__":
    main()
