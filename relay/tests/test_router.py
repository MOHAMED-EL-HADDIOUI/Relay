import pytest
from app.agent.router import ToolRouter
from app.models.schemas import ToolType


def test_route_database():
    r = ToolRouter()
    d = r.route("SELECT * FROM users")
    assert d.tool == ToolType.DATABASE
    assert d.confidence > 0.5


def test_route_search():
    r = ToolRouter()
    d = r.route("search for AI news")
    assert d.tool == ToolType.SEARCH


def test_route_python():
    r = ToolRouter()
    d = r.route("analyze and compute statistics")
    assert d.tool == ToolType.PYTHON_EXEC


def test_route_api():
    r = ToolRouter()
    d = r.route("call the external API endpoint")
    assert d.tool == ToolType.API_CLIENT


def test_route_default():
    r = ToolRouter()
    d = r.route("xyzzy plugh")
    assert d.confidence <= 0.5


def test_route_has_reason():
    r = ToolRouter()
    d = r.route("query database")
    assert len(d.reason) > 0


def test_route_delete():
    r = ToolRouter()
    d = r.route("DELETE FROM orders")
    assert d.tool == ToolType.DATABASE


def test_route_cache():
    r = ToolRouter()
    d1 = r.route("search for data")
    d2 = r.route("search for data")
    assert d1.tool == d2.tool


def test_route_cache_clear():
    r = ToolRouter()
    r.route("test")
    r.clear_cache()
    assert len(r._route_cache) == 0


def test_route_confidence_range():
    r = ToolRouter()
    for action in ["search", "query", "analyze", "deploy"]:
        d = r.route(action)
        assert 0.0 <= d.confidence <= 1.0


def test_route_insert():
    r = ToolRouter()
    d = r.route("INSERT INTO logs VALUES (1, 'msg')")
    assert d.tool == ToolType.DATABASE


def test_route_update():
    r = ToolRouter()
    d = r.route("UPDATE users SET name='x' WHERE id=1")
    assert d.tool == ToolType.DATABASE


def test_route_create_table():
    r = ToolRouter()
    d = r.route("CREATE TABLE events (id INT)")
    assert d.tool == ToolType.DATABASE


def test_route_python_calculate():
    r = ToolRouter()
    d = r.route("calculate the mean and standard deviation")
    assert d.tool == ToolType.PYTHON_EXEC


def test_route_python_script():
    r = ToolRouter()
    d = r.route("run a python script to process data")
    assert d.tool == ToolType.PYTHON_EXEC


def test_route_api_webhook():
    r = ToolRouter()
    d = r.route("send webhook to external service")
    assert d.tool == ToolType.API_CLIENT


def test_route_api_fetch():
    r = ToolRouter()
    d = r.route("fetch data from the remote API")
    assert d.tool == ToolType.API_CLIENT


def test_route_search_find():
    r = ToolRouter()
    d = r.route("find information about quantum computing")
    assert d.tool == ToolType.SEARCH


def test_route_search_lookup():
    r = ToolRouter()
    d = r.route("lookup the latest research papers")
    assert d.tool == ToolType.SEARCH


def test_route_confidence_high_for_clear_match():
    r = ToolRouter()
    d = r.route("SELECT id, name FROM customers WHERE active = 1")
    assert d.confidence > 0.7
