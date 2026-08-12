import pytest

from app.tools.api_client import APIClientTool


class _FakeResponse:
    def __init__(self, status_code=200, location="", content_type="text/plain", text="ok"):
        self.status_code = status_code
        self._location = location
        self._content_type = content_type
        self._text = text

    @property
    def is_redirect(self) -> bool:
        return 300 <= self.status_code < 400 and bool(self._location)

    @property
    def headers(self):
        return {"location": self._location} if self._location else {"content-type": self._content_type}

    @property
    def text(self):
        return self._text

    def json(self):
        return {"ok": True}


class _FakeClient:
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

    async def request(self, method, url, **kwargs):
        self.calls.append((method, url))
        return self._responses.pop(0)


@pytest.mark.asyncio
async def test_api_client_redirect_revalidated():
    t = APIClientTool()
    t._client = _FakeClient(
        [
            _FakeResponse(302, location="https://example.com/next"),
            _FakeResponse(200),
        ]
    )
    r = await t.execute("https://example.com/start")
    assert r["status"] == "success"
    assert t._client.calls == [("GET", "https://example.com/start"), ("GET", "https://example.com/next")]


@pytest.mark.asyncio
async def test_api_client_redirect_to_private_blocked():
    t = APIClientTool()
    t._client = _FakeClient(
        [
            _FakeResponse(302, location="http://169.254.169.254/latest/meta-data/"),
        ]
    )
    r = await t.execute("https://example.com/start")
    assert r["status"] == "error"
    assert "redirect target" in r["error"]
    assert len(t._client.calls) == 1


@pytest.mark.asyncio
async def test_api_client_redirect_loop_capped():
    t = APIClientTool()
    t._client = _FakeClient(
        [
            _FakeResponse(302, location="https://example.com/a"),
            _FakeResponse(302, location="https://example.com/b"),
            _FakeResponse(302, location="https://example.com/c"),
            _FakeResponse(302, location="https://example.com/d"),
            _FakeResponse(302, location="https://example.com/e"),
        ]
    )
    r = await t.execute("https://example.com/a")
    assert r["status"] == "error"
    assert "Too many redirects" in r["error"]


@pytest.mark.asyncio
async def test_unsupported_method_short_circuits():
    r = await APIClientTool().execute("ftp://example.com/file")
    assert r["status"] == "error"


@pytest.mark.asyncio
async def test_api_client_unsupported_method():
    t = APIClientTool()
    r = await t.execute("https://example.com", method="PATCH")
    assert r["status"] == "error"
    assert "Unsupported method" in r["error"]
    await t.close()


@pytest.mark.asyncio
async def test_api_client_network_error():
    t = APIClientTool()
    r = await t.execute("http://localhost:19999/nonexistent")
    assert r["status"] == "error"
    await t.close()


@pytest.mark.asyncio
async def test_api_client_post():
    t = APIClientTool()
    r = await t.execute("http://localhost:19999/post", method="POST", payload={"key": "value"})
    assert r["status"] == "error"  # connection refused
    await t.close()


@pytest.mark.asyncio
async def test_api_client_put():
    t = APIClientTool()
    r = await t.execute("http://localhost:19999/put", method="PUT", payload={"key": "val"})
    assert r["status"] == "error"
    await t.close()


@pytest.mark.asyncio
async def test_api_client_delete():
    t = APIClientTool()
    r = await t.execute("http://localhost:19999/delete", method="DELETE")
    assert r["status"] == "error"
    await t.close()
