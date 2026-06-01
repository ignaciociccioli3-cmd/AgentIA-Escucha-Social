import asyncio

from app.brightdata.client import BrightDataClient


def test_brightdata_client_builds_redacted_logging_headers() -> None:
    client = BrightDataClient(api_key="secret-token")

    assert client.headers()["Authorization"] == "Bearer secret-token"
    assert client.safe_headers_for_logging()["Authorization"] == "Bearer [REDACTED]"
    assert "secret-token" not in str(client.safe_headers_for_logging())


def test_trigger_dataset_extracts_snapshot_id(monkeypatch) -> None:
    client = BrightDataClient(api_key="secret-token")

    async def fake_request_json(method, path, **kwargs):
        assert method == "POST"
        assert kwargs["json"] == {"input": [{"url": "https://example.com"}]}
        return {"snapshot_id": "snap-123"}

    monkeypatch.setattr(client, "_request_json", fake_request_json)

    snapshot_id = asyncio.run(client.trigger_dataset("dataset-id", [{"url": "https://example.com"}]))

    assert snapshot_id == "snap-123"


def test_wait_for_snapshot_accepts_ready_done_completed(monkeypatch) -> None:
    async def run_status(status: str) -> dict:
        client = BrightDataClient(api_key="secret-token")

        async def fake_get_progress(snapshot_id):
            return {"snapshot_id": snapshot_id, "status": status}

        monkeypatch.setattr(client, "get_progress", fake_get_progress)
        return await client.wait_for_snapshot("snap-123", timeout_seconds=1, poll_interval_seconds=0)

    for status in ("ready", "done", "completed"):
        result = asyncio.run(run_status(status))
        assert result["status"] == status


def test_download_snapshot_retries_when_snapshot_is_still_building(monkeypatch) -> None:
    client = BrightDataClient(api_key="secret-token")
    responses = [
        {"status": "building", "message": "Dataset is not ready yet, try again in 30s"},
        [{"url": "https://example.com/post/1"}],
    ]

    async def fake_request_json(method, path, **kwargs):
        assert method == "GET"
        return responses.pop(0)

    monkeypatch.setattr(client, "_request_json", fake_request_json)

    result = asyncio.run(
        client.download_snapshot("snap-123", timeout_seconds=1, poll_interval_seconds=0)
    )

    assert result == [{"url": "https://example.com/post/1"}]
