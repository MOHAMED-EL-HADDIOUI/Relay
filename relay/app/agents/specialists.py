from __future__ import annotations

from typing import Any

import structlog

from app.agents.base import AgentCapability, AgentConfig, AgentStatus, AgentType, BaseAgent
from app.sandbox.docker_sandbox import DockerSandbox
from app.tools.api_client import APIClientTool
from app.tools.database import DatabaseTool
from app.tools.python_exec import PythonExecTool
from app.tools.search import SearchTool

logger = structlog.get_logger("relay.agents.specialists")


class ResearchAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(
            AgentConfig(
                name="Research Agent",
                agent_type=AgentType.RESEARCH,
                description="Searches web, documents, and knowledge bases",
                capabilities=[
                    AgentCapability("web_search", "Search the web", ["search"]),
                    AgentCapability("document_retrieval", "Retrieve documents", ["search"]),
                ],
                allowed_tools=["search"],
            )
        )
        self._search = SearchTool()

    async def execute(self, task: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        self.update_state(status=AgentStatus.BUSY)
        try:
            result = await self._search.execute(task)
            self.update_state(status=AgentStatus.IDLE, tasks_completed=self.state.tasks_completed + 1)
            return {"agent": "research", "status": "success", "data": result}
        except Exception as e:
            self.update_state(status=AgentStatus.ERROR, error_message=str(e))
            return {"agent": "research", "status": "error", "error": str(e)}

    async def handle_message(self, message: dict[str, Any]) -> dict[str, Any] | None:
        if message.get("type") == "SEARCH_REQUEST":
            query = message.get("payload", {}).get("query", "")
            result = await self._search.execute(query)
            return {"type": "SEARCH_RESULT", "payload": result}
        return None


class CodingAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(
            AgentConfig(
                name="Coding Agent",
                agent_type=AgentType.CODING,
                description="Writes and executes code in a sandboxed environment",
                capabilities=[
                    AgentCapability("code_generation", "Generate code", ["python_exec"]),
                    AgentCapability("code_analysis", "Analyze code", ["python_exec"]),
                    AgentCapability("testing", "Write and run tests", ["python_exec"]),
                ],
                allowed_tools=["python_exec"],
                max_cost_usd=5.0,
            )
        )
        self._executor = PythonExecTool()
        self._sandbox = DockerSandbox()

    async def execute(self, task: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        self.update_state(status=AgentStatus.BUSY)
        try:
            result = await self._sandbox.execute(task)
            self.update_state(status=AgentStatus.IDLE, tasks_completed=self.state.tasks_completed + 1)
            return {"agent": "coding", "status": "success", "data": result}
        except Exception as e:
            self.update_state(status=AgentStatus.ERROR, error_message=str(e))
            return {"agent": "coding", "status": "error", "error": str(e)}

    async def handle_message(self, message: dict[str, Any]) -> dict[str, Any] | None:
        if message.get("type") == "CODE_REQUEST":
            code = message.get("payload", {}).get("code", "")
            result = await self._sandbox.execute(code)
            return {"type": "CODE_RESULT", "payload": result}
        return None


class DataAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(
            AgentConfig(
                name="Data Agent",
                agent_type=AgentType.DATA,
                description="Queries databases and performs analytics",
                capabilities=[
                    AgentCapability("sql_query", "Execute SQL", ["database"]),
                    AgentCapability("analytics", "Data analysis", ["python_exec", "database"]),
                    AgentCapability("visualization", "Create visualizations", ["python_exec"]),
                ],
                allowed_tools=["database", "python_exec"],
            )
        )
        self._db = DatabaseTool()

    async def execute(self, task: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        import re

        sql_ish = re.search(
            r"\b(select|with|show|explain|describe|pragma)\b",
            task.lower(),
        )
        if sql_ish:
            self.update_state(status=AgentStatus.BUSY)
            try:
                result = await self._db.execute(task.strip())
                self.update_state(status=AgentStatus.IDLE, tasks_completed=self.state.tasks_completed + 1)
                return {"agent": "data", "status": "success", "data": result}
            except Exception as e:
                self.update_state(status=AgentStatus.ERROR, error_message=str(e))
                return {"agent": "data", "status": "error", "error": str(e)}

        # No analytics engine is wired into the Data agent. Do not fabricate an
        # "analysis" string; surface the capability boundary instead.
        self.update_state(status=AgentStatus.ERROR, error_message="analytics engine not configured")
        return {
            "agent": "data",
            "status": "error",
            "error": "Non-SQL analytics are not supported: no analytics engine is configured",
        }

    async def handle_message(self, message: dict[str, Any]) -> dict[str, Any] | None:
        if message.get("type") == "SQL_REQUEST":
            query = message.get("payload", {}).get("query", "")
            result = await self._db.execute(query)
            return {"type": "SQL_RESULT", "payload": result}
        return None


class DevOpsAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(
            AgentConfig(
                name="DevOps Agent",
                agent_type=AgentType.DEVOPS,
                description="Manages infrastructure, deployments, and cloud services",
                capabilities=[
                    AgentCapability("deployment", "Deploy applications", ["api_client"]),
                    AgentCapability("infrastructure", "Manage infrastructure", ["api_client", "python_exec"]),
                    AgentCapability("monitoring", "Check system health", ["api_client"]),
                ],
                allowed_tools=["api_client", "python_exec"],
                max_cost_usd=15.0,
            )
        )
        self._api = APIClientTool()

    async def execute(self, task: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        # No deployment/cloud provider is configured. Refuse to claim a
        # deployment happened instead of returning a fabricated success.
        self.update_state(
            status=AgentStatus.ERROR,
            error_message="no deployment provider configured",
        )
        return {
            "agent": "devops",
            "status": "error",
            "error": "No deployment provider is configured; refusing to fabricate a deployment",
        }

    async def handle_message(self, message: dict[str, Any]) -> dict[str, Any] | None:
        if message.get("type") == "DEPLOY_REQUEST":
            return {
                "type": "DEPLOY_RESULT",
                "payload": {
                    "status": "error",
                    "reason": "No deployment provider configured",
                },
            }
        return None


class SecurityAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(
            AgentConfig(
                name="Security Agent",
                agent_type=AgentType.SECURITY,
                description="Performs security audits and vulnerability scans",
                capabilities=[
                    AgentCapability("security_audit", "Audit code for vulnerabilities", ["python_exec"]),
                    AgentCapability("dependency_scan", "Scan dependencies", ["python_exec", "search"]),
                ],
                allowed_tools=["python_exec", "search"],
            )
        )
        self._search = SearchTool()

    async def execute(self, task: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        # No vulnerability scanner is wired into this agent. Do not print a
        # made-up "no critical vulnerabilities" verdict.
        self.update_state(
            status=AgentStatus.ERROR,
            error_message="security scanner not configured",
        )
        return {
            "agent": "security",
            "status": "error",
            "error": "No security scanner is configured; refusing to fabricate an audit verdict",
        }

    async def handle_message(self, message: dict[str, Any]) -> dict[str, Any] | None:
        if message.get("type") == "AUDIT_REQUEST":
            target = message.get("payload", {}).get("target", "")
            return {
                "type": "AUDIT_RESULT",
                "payload": {
                    "target": target,
                    "status": "error",
                    "reason": "No security scanner configured; no audit performed",
                },
            }
        return None


def create_default_agents() -> dict[str, BaseAgent]:
    return {
        "research": ResearchAgent(),
        "coding": CodingAgent(),
        "data": DataAgent(),
        "devops": DevOpsAgent(),
        "security": SecurityAgent(),
    }
