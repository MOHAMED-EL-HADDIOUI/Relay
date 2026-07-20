from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def build_context() -> dict:
    """Build the dependency context for benchmarks."""
    from app.agent.planner import PlannerAgent
    from app.agent.router import ToolRouter
    from app.agents.capability_matcher import CapabilityMatcher
    from app.agents.registry import AgentRegistry
    from app.governance.budget import BudgetManager
    from app.governance.policies import PolicyEngine
    from app.memory.lifecycle import MemoryLifecycle
    from app.memory.shared_memory import SharedMemory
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
        "memory_lifecycle": MemoryLifecycle(),
        "trace_store": trace_store,
        "agent_registry": AgentRegistry(),
        "capability_matcher": CapabilityMatcher(),
        "policy_engine": PolicyEngine(),
        "budget_manager": BudgetManager(),
    }


async def run_benchmarks(args) -> None:
    from app.bench.models import BenchmarkRun
    from app.bench.reports.generator import ReportGenerator
    from app.bench.runner import BenchmarkRunner

    context = build_context()
    runner = BenchmarkRunner(context)

    categories = args.categories.split(",") if args.categories else None
    scenario_ids = args.scenarios.split(",") if args.scenarios else None

    if scenario_ids:
        result = await runner.run_ids(scenario_ids)
    else:
        result = await runner.run_all(categories=categories)

    run = BenchmarkRun(
        run_id=result.run_id,
        name=args.name or f"Benchmark {result.run_id}",
        description=args.description or "",
        results=result,
        config={"categories": categories, "scenarios": scenario_ids},
    )

    gen = ReportGenerator()

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    if "json" in args.formats:
        path = output_dir / f"{result.run_id}.json"
        path.write_text(gen.generate_json(result, run))
        print(f"JSON report: {path}")

    if "markdown" in args.formats or "md" in args.formats:
        path = output_dir / f"{result.run_id}.md"
        path.write_text(gen.generate_markdown(result, run))
        print(f"Markdown report: {path}")

    if "csv" in args.formats:
        path = output_dir / f"{result.run_id}.csv"
        path.write_text(gen.generate_csv(result))
        print(f"CSV report: {path}")

    if "html" in args.formats:
        path = output_dir / f"{result.run_id}.html"
        path.write_text(gen.generate_html(result, run))
        print(f"HTML report: {path}")

    print(f"\nBenchmark: {result.run_id}")
    print(f"Accuracy: {result.accuracy:.1%} ({result.passed_scenarios}/{result.total_scenarios})")
    print(f"Avg Latency: {result.avg_latency_ms:.0f}ms")
    print(f"Total Tokens: {result.total_tokens:,}")
    print(f"Total Cost: ${result.total_cost_usd:.4f}")

    if result.failed_scenarios > 0:
        print("\nFailed scenarios:")
        for r in result.scenario_results:
            if not r.passed:
                print(f"  - {r.scenario_id}: {r.error or 'assertion failed'}")

    sys.exit(0 if result.failed_scenarios == 0 else 1)


def main():
    parser = argparse.ArgumentParser(
        prog="relaybench",
        description="RelayBench - AI Agent Platform Evaluation Suite",
    )
    parser.add_argument("--name", type=str, help="Benchmark run name")
    parser.add_argument("--description", type=str, help="Benchmark run description")
    parser.add_argument(
        "--categories",
        type=str,
        help="Comma-separated categories: planning,routing,safety,memory,agent_selection,multi_agent,reliability",
    )
    parser.add_argument("--scenarios", type=str, help="Comma-separated scenario IDs to run")
    parser.add_argument("--output", type=str, default="./bench-results", help="Output directory")
    parser.add_argument(
        "--formats",
        type=str,
        default="json,markdown,html",
        help="Comma-separated output formats: json,markdown,md,csv,html",
    )
    args = parser.parse_args()
    asyncio.run(run_benchmarks(args))


if __name__ == "__main__":
    main()
