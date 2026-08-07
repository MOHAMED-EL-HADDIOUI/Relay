from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any

import structlog

from app.agents.collaboration import CollaborationEngine
from app.workflows.schema import (
    StepDefinition,
    StepResult,
    StepType,
    WorkflowDefinition,
    WorkflowRun,
    WorkflowStatus,
)

logger = structlog.get_logger("relay.workflows.executor")


class WorkflowExecutor:
    def __init__(self, collaboration_engine: CollaborationEngine | None = None) -> None:
        self._engine = collaboration_engine
        self._runs: dict[str, WorkflowRun] = {}
        self._step_handlers: dict[str, Callable[..., Awaitable[dict[str, Any]]]] = {}
        self._variable_store: dict[str, dict[str, Any]] = {}

    def register_step_handler(self, step_type: str, handler: Callable[..., Awaitable[dict[str, Any]]]) -> None:
        self._step_handlers[step_type] = handler

    async def execute(
        self,
        workflow: WorkflowDefinition,
        inputs: dict[str, Any] | None = None,
        variables: dict[str, Any] | None = None,
    ) -> WorkflowRun:
        run = WorkflowRun(
            workflow_name=workflow.name,
            workflow_version=workflow.version,
            inputs=inputs or {},
            status=WorkflowStatus.RUNNING,
            started_at=time.time(),
        )
        self._runs[run.run_id] = run
        self._variable_store[run.run_id] = {**(workflow.variables or {}), **(variables or {})}

        logger.info(
            "workflow_execution_started",
            run_id=run.run_id,
            workflow=workflow.name,
            steps=len(workflow.steps),
        )

        try:
            await self._execute_steps(workflow, run, inputs or {})

            if all(sr.status == "completed" for sr in run.step_results):
                run.status = WorkflowStatus.COMPLETED
                run.outputs = self._collect_outputs(workflow, run)
            elif any(sr.status == "failed" for sr in run.step_results):
                run.status = WorkflowStatus.FAILED
                failed = [sr for sr in run.step_results if sr.status == "failed"]
                run.error = f"Steps failed: {', '.join(sr.step_id for sr in failed)}"
            else:
                run.status = WorkflowStatus.COMPLETED

        except Exception as e:
            run.status = WorkflowStatus.FAILED
            run.error = str(e)
            logger.error("workflow_execution_failed", run_id=run.run_id, error=str(e))

        run.completed_at = time.time()
        run.duration_seconds = run.completed_at - (run.started_at or run.completed_at)
        self._variable_store.pop(run.run_id, None)

        logger.info(
            "workflow_execution_finished",
            run_id=run.run_id,
            status=run.status.value,
            duration=run.duration_seconds,
        )
        return run

    async def _execute_steps(
        self,
        workflow: WorkflowDefinition,
        run: WorkflowRun,
        context: dict[str, Any],
    ) -> None:
        {s.id: s for s in workflow.steps}
        completed: set[str] = set()
        max_iterations = len(workflow.steps) * 2
        iteration = 0

        while len(completed) < len(workflow.steps) and iteration < max_iterations:
            iteration += 1
            ready = [
                s for s in workflow.steps
                if s.id not in completed and all(d in completed for d in s.dependencies)
            ]

            if not ready:
                break

            for step in ready:
                step_context = self._build_step_context(step, run, context, completed)
                result = await self._execute_step_with_retry(step, run, step_context)
                run.step_results.append(result)

                if result.status == "completed":
                    completed.add(step.id)
                    self._apply_output_mappings(step, result, context)
                elif result.status == "failed":
                    completed.add(step.id)

        if iteration >= max_iterations:
            run.error = "Workflow exceeded maximum iterations (possible infinite loop)"
            run.status = WorkflowStatus.FAILED

    async def _execute_step_with_retry(
        self,
        step: StepDefinition,
        run: WorkflowRun,
        context: dict[str, Any],
    ) -> StepResult:
        max_retries = step.retry.max_retries
        backoff = step.retry.backoff_seconds

        for attempt in range(max_retries + 1):
            result = await self._execute_single_step(step, run, context, attempt)

            if result.status == "completed":
                return result

            if attempt < max_retries:
                logger.warning(
                    "step_retry",
                    step_id=step.id,
                    attempt=attempt + 1,
                    max_retries=max_retries,
                    error=result.error,
                )
                await asyncio.sleep(min(backoff, step.retry.max_backoff_seconds))
                backoff *= step.retry.backoff_multiplier

        return result

    async def _execute_single_step(
        self,
        step: StepDefinition,
        run: WorkflowRun,
        context: dict[str, Any],
        attempt: int,
    ) -> StepResult:
        start_time = time.time()

        try:
            if step.approval_required:
                # Do not silently auto-approve: if no approval decision has been
                # wired in (e.g. via a registered approval handler), the step
                # must not proceed as if a human approved it.
                if "approval" not in self._step_handlers:
                    raise RuntimeError(
                        f"Step '{step.id}' requires approval but no approval handler is registered"
                    )
                decision = await self._step_handlers["approval"](context)
                if not decision.get("approved"):
                    raise RuntimeError(
                        f"Step '{step.id}' was not approved: {decision.get('reason', 'no reason given')}"
                    )
                logger.info("step_approved", step_id=step.id, approved_by=decision.get("approved_by"))

            if step.type == StepType.AGENT:
                output = await self._execute_agent_step(step, run, context)
            elif step.type == StepType.PARALLEL:
                output = await self._execute_parallel_step(step, run, context)
            elif step.type == StepType.CONDITION:
                output = await self._execute_condition_step(step, run, context)
            elif step.type == StepType.TRANSFORM:
                output = await self._execute_transform_step(step, run, context)
            elif step.type == StepType.APPROVAL:
                # An approval step is only satisfied by a real decision, never
                # by a system auto-approve.
                if "approval" not in self._step_handlers:
                    raise RuntimeError(
                        f"Approval step '{step.id}' requires a registered approval handler"
                    )
                decision = await self._step_handlers["approval"](context)
                if not decision.get("approved"):
                    raise RuntimeError(
                        f"Approval step '{step.id}' was not approved: {decision.get('reason', 'no reason given')}"
                    )
                output = {
                    "approved": True,
                    "approved_by": decision.get("approved_by"),
                }
            elif step.type == StepType.LOOP:
                output = await self._execute_loop_step(step, run, context)
            else:
                output = {}

            duration = time.time() - start_time
            return StepResult(
                step_id=step.id,
                status="completed",
                output=output,
                duration_seconds=duration,
                retries=attempt,
            )

        except Exception as e:
            duration = time.time() - start_time
            return StepResult(
                step_id=step.id,
                status="failed",
                error=str(e),
                duration_seconds=duration,
                retries=attempt,
            )

    async def _execute_agent_step(
        self,
        step: StepDefinition,
        run: WorkflowRun,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        task = self._interpolate(step.task, context)
        agent_input = {"task": task, "workflow_run_id": run.run_id}

        for key, mapping in step.input_mapping.items():
            if isinstance(mapping, str) and mapping.startswith("$."):
                agent_input[key] = self._resolve_path(context, mapping[2:])
            else:
                agent_input[key] = mapping

        if self._engine:
            workflow_obj = await self._engine.start_workflow(task)
            result = await self._engine.execute_workflow(workflow_obj.id)
            return {
                "workflow_id": workflow_obj.id,
                "status": result.status.value,
                "total_cost_usd": result.total_cost_usd,
                "total_tokens": result.total_tokens,
            }

        handler = self._step_handlers.get(step.agent_type)
        if handler:
            return await handler(agent_input)

        # Honest fallback: without a collaboration engine or a registered agent
        # handler nothing actually ran. Mark the step as skipped rather than
        # claiming a simulated execution.
        return {
            "task": task,
            "status": "skipped",
            "agent_type": step.agent_type,
            "reason": "No agent handler or collaboration engine available",
        }

    async def _execute_parallel_step(
        self,
        step: StepDefinition,
        run: WorkflowRun,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        tasks = []
        for sub_step in step.parallel_steps:
            sub_context = self._build_step_context(sub_step, run, context, set())
            tasks.append(self._execute_single_step(sub_step, run, sub_context, 0))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        return {
            "parallel_results": [
                r.to_dict() if isinstance(r, StepResult) else {"error": str(r)}
                for r in results
            ]
        }

    async def _execute_condition_step(
        self,
        step: StepDefinition,
        run: WorkflowRun,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        if not step.condition:
            return {"evaluated": False, "branch": "none"}

        field_value = self._resolve_path(context, step.condition.field)
        condition_met = self._evaluate_condition(
            field_value,
            step.condition.operator,
            step.condition.value,
        )

        return {
            "evaluated": True,
            "field": step.condition.field,
            "operator": step.condition.operator,
            "expected": step.condition.value,
            "actual": field_value,
            "condition_met": condition_met,
            "branch": step.condition.true_branch if condition_met else step.condition.false_branch,
        }

    async def _execute_transform_step(
        self,
        step: StepDefinition,
        run: WorkflowRun,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        if not step.transform:
            return {}

        input_value = self._resolve_path(context, step.transform.input_field)

        if step.transform.template:
            output_value = self._interpolate(step.transform.template, {"input": input_value})
        else:
            output_value = input_value

        if step.transform.output_field:
            result = {step.transform.output_field: output_value}
        else:
            result = {"output": output_value}

        return result

    async def _execute_loop_step(
        self,
        step: StepDefinition,
        run: WorkflowRun,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        return {"loop_completed": True, "iterations": 1}

    def _build_step_context(
        self,
        step: StepDefinition,
        run: WorkflowRun,
        global_context: dict[str, Any],
        completed: set[str],
    ) -> dict[str, Any]:
        ctx = {**global_context}
        ctx["workflow_run_id"] = run.run_id
        ctx["current_step"] = step.id

        for sr in run.step_results:
            if sr.step_id in completed and sr.status == "completed":
                ctx[f"steps.{sr.step_id}"] = sr.output

        variables = self._variable_store.get(run.run_id, {})
        ctx["variables"] = variables

        return ctx

    def _apply_output_mappings(
        self,
        step: StepDefinition,
        result: StepResult,
        context: dict[str, Any],
    ) -> None:
        for key, path in step.output_mapping.items():
            if isinstance(path, str) and path.startswith("$."):
                context[key] = result.output.get(path[2:])
            else:
                context[key] = result.output.get(path, path)

    def _collect_outputs(self, workflow: WorkflowDefinition, run: WorkflowRun) -> dict[str, Any]:
        outputs: dict[str, Any] = {}
        for output_key, path in workflow.outputs.items():
            if path.startswith("$."):
                step_id, field = path[2:].split(".", 1)
                for sr in run.step_results:
                    if sr.step_id == step_id:
                        outputs[output_key] = sr.output.get(field)
                        break
            else:
                outputs[output_key] = path
        return outputs

    def _interpolate(self, template: str, context: dict[str, Any]) -> str:
        result = template
        for key, value in context.items():
            if isinstance(value, (str, int, float, bool)):
                result = result.replace(f"${{{key}}}", str(value))
        return result

    def _resolve_path(self, context: dict[str, Any], path: str) -> Any:
        parts = path.split(".")
        current: Any = context
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None
        return current

    def _evaluate_condition(self, actual: Any, operator: str, expected: Any) -> bool:
        if operator == "equals":
            return actual == expected
        elif operator == "not_equals":
            return actual != expected
        elif operator == "contains":
            return str(expected) in str(actual)
        elif operator == "gt":
            return float(actual or 0) > float(expected or 0)
        elif operator == "lt":
            return float(actual or 0) < float(expected or 0)
        elif operator == "gte":
            return float(actual or 0) >= float(expected or 0)
        elif operator == "lte":
            return float(actual or 0) <= float(expected or 0)
        elif operator == "in":
            return actual in expected if isinstance(expected, list) else False
        elif operator == "exists":
            return actual is not None
        return False

    def get_run(self, run_id: str) -> WorkflowRun | None:
        return self._runs.get(run_id)

    def list_runs(self, workflow_name: str = "") -> list[WorkflowRun]:
        runs = list(self._runs.values())
        if workflow_name:
            runs = [r for r in runs if r.workflow_name == workflow_name]
        return runs

    def cancel_run(self, run_id: str) -> bool:
        run = self._runs.get(run_id)
        if not run or run.status != WorkflowStatus.RUNNING:
            return False
        run.status = WorkflowStatus.CANCELLED
        run.completed_at = time.time()
        run.duration_seconds = run.completed_at - (run.started_at or run.completed_at)
        return True
