from __future__ import annotations

import time
import uuid
from pathlib import Path
from typing import Any

from app.workflows.parser import WorkflowParseError, WorkflowParser
from app.workflows.schema import WorkflowDefinition


class WorkflowRegistry:
    def __init__(self) -> None:
        self._workflows: dict[str, dict[str, Any]] = {}
        self._parser = WorkflowParser()

    def register(
        self,
        name: str,
        workflow: WorkflowDefinition,
        description: str = "",
        tags: list[str] | None = None,
        author: str = "",
    ) -> str:
        workflow_id = str(uuid.uuid4())[:8]
        self._workflows[name] = {
            "id": workflow_id,
            "name": name,
            "version": workflow.version,
            "description": description or workflow.description,
            "tags": tags or workflow.tags,
            "author": author or workflow.author,
            "workflow": workflow,
            "created_at": time.time(),
            "usage_count": 0,
        }
        return workflow_id

    def register_yaml(self, name: str, yaml_content: str, **kwargs: Any) -> str:
        workflow = self._parser.parse_yaml(yaml_content)
        return self.register(name, workflow, **kwargs)

    def register_file(self, file_path: str, name: str = "", **kwargs: Any) -> str:
        workflow = self._parser.parse_file(file_path)
        if not name:
            name = Path(file_path).stem
        return self.register(name, workflow, **kwargs)

    def get(self, name: str) -> WorkflowDefinition | None:
        entry = self._workflows.get(name)
        if entry:
            entry["usage_count"] += 1
            return entry["workflow"]
        return None

    def get_metadata(self, name: str) -> dict[str, Any] | None:
        entry = self._workflows.get(name)
        if not entry:
            return None
        return {
            "id": entry["id"],
            "name": entry["name"],
            "version": entry["version"],
            "description": entry["description"],
            "tags": entry["tags"],
            "author": entry["author"],
            "created_at": entry["created_at"],
            "usage_count": entry["usage_count"],
            "steps_count": len(entry["workflow"].steps),
        }

    def list_workflows(self, tag: str = "") -> list[dict[str, Any]]:
        results = []
        for _name, entry in self._workflows.items():
            if tag and tag not in entry["tags"]:
                continue
            results.append(
                {
                    "id": entry["id"],
                    "name": entry["name"],
                    "version": entry["version"],
                    "description": entry["description"],
                    "tags": entry["tags"],
                    "author": entry["author"],
                    "usage_count": entry["usage_count"],
                    "steps_count": len(entry["workflow"].steps),
                }
            )
        return results

    def remove(self, name: str) -> bool:
        if name in self._workflows:
            del self._workflows[name]
            return True
        return False

    def update(self, name: str, workflow: WorkflowDefinition) -> bool:
        if name not in self._workflows:
            return False
        self._workflows[name]["workflow"] = workflow
        self._workflows[name]["version"] = workflow.version
        return True

    def to_yaml(self, name: str) -> str | None:
        workflow = self.get(name)
        if not workflow:
            return None
        return self._parser.to_yaml(workflow)

    def to_json(self, name: str) -> str | None:
        workflow = self.get(name)
        if not workflow:
            return None
        return self._parser.to_json(workflow)

    def validate(self, name: str) -> dict[str, Any]:
        workflow = self.get(name)
        if not workflow:
            return {"valid": False, "errors": [f"Workflow '{name}' not found"]}

        errors: list[str] = []
        if not workflow.name:
            errors.append("Workflow has no name")
        if not workflow.steps:
            errors.append("Workflow has no steps")

        for step in workflow.steps:
            if step.type.value == "agent" and not step.agent_type:
                errors.append(f"Step '{step.id}' has no agent_type")
            if step.type.value == "agent" and not step.task:
                errors.append(f"Step '{step.id}' has no task")

        return {"valid": len(errors) == 0, "errors": errors}

    def export_all(self) -> dict[str, str]:
        result = {}
        for name in self._workflows:
            yaml_content = self.to_yaml(name)
            if yaml_content:
                result[name] = yaml_content
        return result

    def import_from_directory(self, directory: str) -> list[str]:
        imported = []
        path = Path(directory)
        if not path.exists():
            return imported

        for file in sorted(path.glob("*.yaml")) + sorted(path.glob("*.yml")) + sorted(path.glob("*.json")):
            try:
                name = file.stem
                self.register_file(str(file), name)
                imported.append(name)
            except WorkflowParseError:
                continue

        return imported
