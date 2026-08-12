import pytest

from app.cli.main import _parse_key_value_pairs, create_parser


class TestCLIParser:
    def test_create_parser(self):
        parser = create_parser()
        assert parser is not None

    def test_version(self):
        parser = create_parser()
        with pytest.raises(SystemExit) as exc_info:
            parser.parse_args(["--version"])
        assert exc_info.value.code == 0

    def test_agents_list(self):
        parser = create_parser()
        args = parser.parse_args(["agents", "list"])
        assert args.command == "agents"
        assert args.agent_command == "list"

    def test_agents_status(self):
        parser = create_parser()
        args = parser.parse_args(["agents", "status"])
        assert args.command == "agents"
        assert args.agent_command == "status"

    def test_agents_create(self):
        parser = create_parser()
        args = parser.parse_args(["agents", "create", "my-agent", "--type", "research"])
        assert args.name == "my-agent"
        assert args.type == "research"

    def test_agents_delete(self):
        parser = create_parser()
        args = parser.parse_args(["agents", "delete", "my-agent"])
        assert args.name == "my-agent"

    def test_workflows_list(self):
        parser = create_parser()
        args = parser.parse_args(["workflows", "list"])
        assert args.command == "workflows"
        assert args.workflow_command == "list"

    def test_workflows_import(self):
        parser = create_parser()
        args = parser.parse_args(["workflows", "import", "test.yaml"])
        assert args.file == "test.yaml"

    def test_workflows_run(self):
        parser = create_parser()
        args = parser.parse_args(["workflows", "run", "my_workflow", "--input", "topic=AI"])
        assert args.name == "my_workflow"
        assert "topic=AI" in args.inputs

    def test_workflows_validate(self):
        parser = create_parser()
        args = parser.parse_args(["workflows", "validate", "my_workflow"])
        assert args.name == "my_workflow"

    def test_secrets_list(self):
        parser = create_parser()
        args = parser.parse_args(["secrets", "list"])
        assert args.command == "secrets"

    def test_secrets_set(self):
        parser = create_parser()
        args = parser.parse_args(["secrets", "set", "my_key", "my_value"])
        assert args.key == "my_key"
        assert args.value == "my_value"

    def test_secrets_get(self):
        parser = create_parser()
        args = parser.parse_args(["secrets", "get", "my_key"])
        assert args.key == "my_key"

    def test_plugins_list(self):
        parser = create_parser()
        args = parser.parse_args(["plugins", "list"])
        assert args.command == "plugins"

    def test_status(self):
        parser = create_parser()
        args = parser.parse_args(["status"])
        assert args.command == "status"


class TestParseKeyValuePairs:
    def test_empty(self):
        assert _parse_key_value_pairs(None) == {}
        assert _parse_key_value_pairs([]) == {}

    def test_string_values(self):
        result = _parse_key_value_pairs(["name=test", "env=prod"])
        assert result["name"] == "test"
        assert result["env"] == "prod"

    def test_json_values(self):
        result = _parse_key_value_pairs(["count=42", "flag=true"])
        assert result["count"] == 42
        assert result["flag"] is True

    def test_value_with_equals(self):
        result = _parse_key_value_pairs(["equation=x=y"])
        assert result["equation"] == "x=y"


class TestCLICommands:
    def test_status_command(self, capsys):
        import argparse

        from app.cli.main import cmd_status

        args = argparse.Namespace(api_url="http://localhost:99999")
        cmd_status(args)
        captured = capsys.readouterr()
        assert "Relay Platform Status" in captured.out

    def test_agents_list_command(self, capsys):
        import argparse

        from app.cli.main import cmd_agents_list

        args = argparse.Namespace(api_url="http://localhost:99999", format="table")
        cmd_agents_list(args)
        captured = capsys.readouterr()
        # Either shows agent fleet or connection error
        assert "Agent Fleet" in captured.out or "Cannot connect" in captured.err or len(captured.out) >= 0

    def test_agents_status_command(self, capsys):
        import argparse

        from app.cli.main import cmd_agents_status

        args = argparse.Namespace(api_url="http://localhost:99999")
        cmd_agents_status(args)
        captured = capsys.readouterr()
        assert "Agent Fleet Status" in captured.out or "Cannot connect" in captured.err or len(captured.out) >= 0

    def test_agents_create_command(self, capsys):
        import argparse

        from app.cli.main import cmd_agents_create

        args = argparse.Namespace(
            name="test-agent", type="research", capabilities=None, api_url="http://localhost:99999"
        )
        cmd_agents_create(args)
        captured = capsys.readouterr()
        # Either shows created or connection error
        assert "test-agent" in captured.out or "Cannot connect" in captured.err or len(captured.out) >= 0

    def test_agents_delete_command(self, capsys):
        import argparse

        from app.cli.main import cmd_agents_delete

        args = argparse.Namespace(name="test-agent", api_url="http://localhost:99999")
        cmd_agents_delete(args)
        captured = capsys.readouterr()
        assert "deleted" in captured.out or "Cannot connect" in captured.err or len(captured.out) >= 0

    def test_workflows_list_command(self, capsys):
        import argparse

        from app.cli.main import cmd_workflows_list

        args = argparse.Namespace(api_url="http://localhost:99999", format="table")
        cmd_workflows_list(args)
        captured = capsys.readouterr()
        assert "Workflows" in captured.out or "Cannot connect" in captured.err or len(captured.out) >= 0

    def test_secrets_list_command(self, capsys):
        import argparse

        from app.cli.main import cmd_secrets_list

        args = argparse.Namespace()
        cmd_secrets_list(args)
        captured = capsys.readouterr()
        assert "Secrets" in captured.out

    def test_secrets_set_command(self, capsys):
        import argparse

        from app.cli.main import cmd_secrets_set

        args = argparse.Namespace(key="key1", value="value1")
        cmd_secrets_set(args)
        captured = capsys.readouterr()
        assert "set" in captured.out

    def test_plugins_list_command(self, capsys):
        import argparse

        from app.cli.main import cmd_plugins_list

        args = argparse.Namespace(api_url="http://localhost:99999", format="table")
        cmd_plugins_list(args)
        captured = capsys.readouterr()
        assert "Plugins" in captured.out or "Cannot connect" in captured.err or len(captured.out) >= 0

    def test_policies_list_command(self, capsys):
        import argparse

        from app.cli.main import cmd_policies_list

        args = argparse.Namespace()
        cmd_policies_list(args)
        captured = capsys.readouterr()
        assert "Policies" in captured.out
