from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.security.rbac import get_current_user
from app.workflows.executor import WorkflowExecutor
from app.workflows.parser import WorkflowParseError, WorkflowParser
from app.workflows.registry import WorkflowRegistry

router = APIRouter(prefix="/api/v3/workflows", tags=["workflows"], dependencies=[Depends(get_current_user)])

_parser = WorkflowParser()
_registry = WorkflowRegistry()
_executor: WorkflowExecutor | None = None


def init_workflows(executor: WorkflowExecutor | None = None) -> None:
    global _executor
    _executor = executor or WorkflowExecutor()


def get_executor() -> WorkflowExecutor:
    if _executor is None:
        init_workflows()
    return _executor


class WorkflowDefineRequest(BaseModel):
    name: str = Field(..., description="Workflow name")
    yaml_content: str = Field(default="", description="YAML workflow definition")
    json_content: str = Field(default="", description="JSON workflow definition")
    description: str = Field(default="", description="Workflow description")
    tags: list[str] = Field(default_factory=list, description="Tags for categorization")
    author: str = Field(default="", description="Workflow author")


class WorkflowRunRequest(BaseModel):
    name: str = Field(..., description="Workflow name to run")
    inputs: dict[str, Any] = Field(default_factory=dict, description="Input values")
    variables: dict[str, Any] = Field(default_factory=dict, description="Workflow variables")


class WorkflowImportRequest(BaseModel):
    yaml_content: str = Field(..., description="YAML workflow content")
    name: str = Field(default="", description="Workflow name (extracted from YAML if empty)")


@router.post("/define")
async def define_workflow(request: WorkflowDefineRequest) -> dict[str, Any]:
    try:
        if request.yaml_content:
            workflow = _parser.parse_yaml(request.yaml_content)
        elif request.json_content:
            workflow = _parser.parse_json(request.json_content)
        else:
            raise HTTPException(status_code=400, detail="Either yaml_content or json_content required")

        workflow_id = _registry.register(
            name=request.name,
            workflow=workflow,
            description=request.description,
            tags=request.tags,
            author=request.author,
        )

        validation = _registry.validate(request.name)
        return {
            "status": "registered",
            "workflow_id": workflow_id,
            "name": request.name,
            "version": workflow.version,
            "steps_count": len(workflow.steps),
            "validation": validation,
        }

    except WorkflowParseError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/run")
async def run_workflow(request: WorkflowRunRequest) -> dict[str, Any]:
    workflow = _registry.get(request.name)
    if not workflow:
        raise HTTPException(status_code=404, detail=f"Workflow '{request.name}' not found")

    executor = get_executor()
    run = await executor.execute(workflow, inputs=request.inputs, variables=request.variables)
    return run.to_dict()


@router.get("/list")
async def list_workflows(tag: str = "") -> dict[str, Any]:
    workflows = _registry.list_workflows(tag=tag)
    return {"workflows": workflows, "total": len(workflows)}


@router.get("/{name}")
async def get_workflow(name: str) -> dict[str, Any]:
    metadata = _registry.get_metadata(name)
    if not metadata:
        raise HTTPException(status_code=404, detail=f"Workflow '{name}' not found")
    return metadata


@router.get("/{name}/yaml")
async def get_workflow_yaml(name: str) -> dict[str, str]:
    yaml_content = _registry.to_yaml(name)
    if not yaml_content:
        raise HTTPException(status_code=404, detail=f"Workflow '{name}' not found")
    return {"yaml": yaml_content, "name": name}


@router.get("/{name}/validate")
async def validate_workflow(name: str) -> dict[str, Any]:
    result = _registry.validate(name)
    if not result["valid"] and "not found" in str(result["errors"]):
        raise HTTPException(status_code=404, detail=f"Workflow '{name}' not found")
    return result


@router.delete("/{name}")
async def delete_workflow(name: str) -> dict[str, str]:
    if not _registry.remove(name):
        raise HTTPException(status_code=404, detail=f"Workflow '{name}' not found")
    return {"status": "deleted", "name": name}


@router.post("/import")
async def import_workflow(request: WorkflowImportRequest) -> dict[str, Any]:
    try:
        workflow = _parser.parse_yaml(request.yaml_content)
        name = request.name or workflow.name
        if not name:
            raise HTTPException(status_code=400, detail="Workflow name required")

        workflow_id = _registry.register(name=name, workflow=workflow)
        return {
            "status": "imported",
            "workflow_id": workflow_id,
            "name": name,
            "version": workflow.version,
            "steps_count": len(workflow.steps),
        }
    except WorkflowParseError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/runs/{run_id}/cancel")
async def cancel_run(run_id: str) -> dict[str, str]:
    executor = get_executor()
    if executor.cancel_run(run_id):
        return {"status": "cancelled", "run_id": run_id}
    raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found or not cancellable")


@router.get("/runs/{run_id}")
async def get_run(run_id: str) -> dict[str, Any]:
    executor = get_executor()
    run = executor.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found")
    return run.to_dict()


@router.get("/runs")
async def list_runs(workflow_name: str = "") -> dict[str, Any]:
    executor = get_executor()
    runs = executor.list_runs(workflow_name=workflow_name)
    return {"runs": [r.to_dict() for r in runs], "total": len(runs)}
