import textwrap

import pytest

from app.plugins.base import PluginBase
from app.plugins.loader import PluginLoader

VALID_MANIFEST = {
    "name": "demo-plugin",
    "version": "1.2.3",
    "description": "A demo plugin",
    "entry_point": "plugin.py",
    "type": "agent",
}


def _write_plugin(tmp_path, manifest: dict, code: str) -> str:
    d = tmp_path / "demo-plugin"
    d.mkdir()
    (d / "plugin.yaml").write_text(
        textwrap.dedent(
            f"""\
            name: {manifest['name']}
            version: {manifest['version']}
            description: {manifest.get('description', 'd')}
            entry_point: {manifest['entry_point']}
            type: {manifest['type']}
            """
        ),
        encoding="utf-8",
    )
    (d / manifest["entry_point"]).write_text(textwrap.dedent(code), encoding="utf-8")
    return str(d)


def test_load_from_path_ok(tmp_path):
    code = """
    from app.plugins.base import PluginBase

    class MyPlugin(PluginBase):
        def __init__(self):
            super().__init__(name="MyPlugin", version="1.0")
    """
    path = _write_plugin(tmp_path, VALID_MANIFEST, code)
    manifest, cls = PluginLoader().load_from_path(path)
    assert manifest.name == "demo-plugin"
    assert cls.__name__ == "MyPlugin"


def test_load_from_path_missing_manifest(tmp_path):
    d = tmp_path / "empty"
    d.mkdir()
    with pytest.raises(FileNotFoundError):
        PluginLoader().load_from_path(str(d))


def test_load_from_path_invalid_manifest(tmp_path):
    manifest = dict(VALID_MANIFEST)
    manifest["type"] = "bogus_type"
    plugin_dir = _write_plugin(tmp_path, manifest, "")
    with pytest.raises(ValueError):
        PluginLoader().load_from_path(plugin_dir)


def test_load_from_path_missing_entry(tmp_path):
    manifest = dict(VALID_MANIFEST)
    manifest["entry_point"] = "missing.py"
    d = tmp_path / "demo-plugin"
    d.mkdir()
    (d / "plugin.yaml").write_text(
        textwrap.dedent(
            f"""\
            name: {manifest['name']}
            version: {manifest['version']}
            description: {manifest['description']}
            entry_point: {manifest['entry_point']}
            type: {manifest['type']}
            """
        ),
        encoding="utf-8",
    )
    with pytest.raises(FileNotFoundError):
        PluginLoader().load_from_path(str(d))


def test_load_from_path_no_plugin_class(tmp_path):
    plugin_dir = _write_plugin(tmp_path, VALID_MANIFEST, "value = 42\n")
    with pytest.raises(TypeError):
        PluginLoader().load_from_path(plugin_dir)


def test_load_from_dict_ok_and_invalid():
    loader = PluginLoader()
    manifest, cls = loader.load_from_dict(VALID_MANIFEST, PluginBase)
    assert manifest.name == "demo-plugin"
    assert cls is PluginBase
    bad = dict(VALID_MANIFEST)
    bad["version"] = "not-a-tag"
    with pytest.raises(ValueError):
        loader.load_from_dict(bad, PluginBase)
