import pytest

from app.secrets.manager import SecretsManager


@pytest.fixture
def sm():
    return SecretsManager()


@pytest.mark.asyncio
async def test_secrets_set_and_get(sm):
    await sm.set_secret("MY_KEY", "secret_value")
    val = await sm.get_secret("MY_KEY")
    assert val == "secret_value"


@pytest.mark.asyncio
async def test_secrets_get_nonexistent(sm):
    val = await sm.get_secret("NONEXISTENT")
    assert val is None


@pytest.mark.asyncio
async def test_secrets_delete(sm):
    await sm.set_secret("TO_DELETE", "value")
    deleted = await sm.delete_secret("TO_DELETE")
    assert deleted is True
    val = await sm.get_secret("TO_DELETE")
    assert val is None


@pytest.mark.asyncio
async def test_secrets_delete_nonexistent(sm):
    deleted = await sm.delete_secret("NONEXISTENT")
    assert deleted is False


@pytest.mark.asyncio
async def test_secrets_list(sm):
    await sm.set_secret("APP_KEY_1", "v1")
    await sm.set_secret("APP_KEY_2", "v2")
    await sm.set_secret("OTHER", "v3")
    keys = await sm.list_secrets(prefix="APP_KEY")
    assert len(keys) == 2


@pytest.mark.asyncio
async def test_secrets_list_all(sm):
    await sm.set_secret("A", "1")
    await sm.set_secret("B", "2")
    keys = await sm.list_secrets()
    assert len(keys) == 2


@pytest.mark.asyncio
async def test_secrets_audit_log(sm):
    await sm.set_secret("KEY", "val")
    await sm.get_secret("KEY")
    await sm.delete_secret("KEY")
    log = sm.get_audit_log()
    assert len(log) == 3
    assert log[0]["action"] == "write"
    assert log[1]["action"] == "read"
    assert log[2]["action"] == "delete"


@pytest.mark.asyncio
async def test_secrets_audit_limit(sm):
    for i in range(5):
        await sm.set_secret(f"KEY_{i}", f"val_{i}")
    log = sm.get_audit_log(limit=3)
    assert len(log) == 3


@pytest.mark.asyncio
async def test_secrets_cache_hit(sm):
    await sm.set_secret("CACHED", "value")
    await sm.get_secret("CACHED")
    val = await sm.get_secret("CACHED")
    assert val == "value"


@pytest.mark.asyncio
async def test_secrets_set_with_metadata(sm):
    await sm.set_secret("META", "val", metadata={"env": "prod"})
    log = sm.get_audit_log()
    assert log[0]["name"] == "META"
