from __future__ import annotations

import asyncio
from typing import Any, Optional

import httpx

from app.brightdata.datasets import FAILED_STATUSES, FINAL_SUCCESS_STATUSES, PENDING_STATUSES


class BrightDataError(RuntimeError):
    pass


class BrightDataClient:
    def __init__(
        self,
        api_key: Optional[str],
        base_url: str = "https://api.brightdata.com",
        timeout_seconds: int = 60,
        retries: int = 3,
        allow_array_payload_fallback: bool = True,
    ) -> None:
        if not api_key:
            raise BrightDataError(
                "BRIGHTDATA_API_KEY is not configured. Set it in the environment or run with --mock."
            )
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.retries = retries
        self.allow_array_payload_fallback = allow_array_payload_fallback

    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

    def safe_headers_for_logging(self) -> dict[str, str]:
        return {"Authorization": "Bearer [REDACTED]", "Content-Type": "application/json"}

    async def trigger_dataset(self, dataset_id: str, inputs: list[dict], format: str = "json") -> str:
        url = f"/datasets/v3/trigger?dataset_id={dataset_id}&include_errors=true&format={format}"
        try:
            payload: Any = {"input": inputs}
            data = await self._request_json("POST", url, json=payload)
        except BrightDataError as exc:
            if not self.allow_array_payload_fallback or not _looks_like_schema_error(str(exc)):
                raise
            data = await self._request_json("POST", url, json=inputs)

        snapshot_id = _extract_snapshot_id(data)
        if not snapshot_id:
            raise BrightDataError(f"Bright Data trigger response did not include snapshot_id: {data}")
        return snapshot_id

    async def get_progress(self, snapshot_id: str) -> dict:
        data = await self._request_json("GET", f"/datasets/v3/progress/{snapshot_id}")
        if not isinstance(data, dict):
            raise BrightDataError(f"Unexpected progress response for snapshot {snapshot_id}: {data}")
        return data

    async def wait_for_snapshot(
        self,
        snapshot_id: str,
        timeout_seconds: int = 1800,
        poll_interval_seconds: int = 10,
    ) -> dict:
        deadline = asyncio.get_running_loop().time() + timeout_seconds
        last_progress: dict[str, Any] = {}

        while True:
            progress = await self.get_progress(snapshot_id)
            last_progress = progress
            status = _normalize_status(progress)
            if status in FINAL_SUCCESS_STATUSES:
                return progress
            if status in FAILED_STATUSES:
                raise BrightDataError(f"Bright Data snapshot {snapshot_id} failed: {progress}")
            if status and status not in PENDING_STATUSES:
                raise BrightDataError(f"Unknown Bright Data snapshot status '{status}': {progress}")
            if asyncio.get_running_loop().time() >= deadline:
                raise BrightDataError(f"Timed out waiting for snapshot {snapshot_id}: {last_progress}")
            await asyncio.sleep(poll_interval_seconds)

    async def download_snapshot(
        self,
        snapshot_id: str,
        format: str = "json",
        timeout_seconds: int = 300,
        poll_interval_seconds: int = 10,
    ) -> list[dict]:
        deadline = asyncio.get_running_loop().time() + timeout_seconds
        last_response: Any = None

        while True:
            data = await self._request_json("GET", f"/datasets/v3/snapshot/{snapshot_id}?format={format}")
            last_response = data
            items = _extract_snapshot_items(data)
            if items is not None:
                return items

            if isinstance(data, dict):
                status = _normalize_status(data)
                message = str(data.get("message", "")).lower()
                if status in FAILED_STATUSES:
                    raise BrightDataError(f"Bright Data snapshot {snapshot_id} failed during download: {data}")
                if status in PENDING_STATUSES or "not ready" in message:
                    if asyncio.get_running_loop().time() >= deadline:
                        raise BrightDataError(
                            f"Timed out downloading snapshot {snapshot_id}: {last_response}"
                        )
                    await asyncio.sleep(poll_interval_seconds)
                    continue

            raise BrightDataError(f"Unexpected snapshot response for {snapshot_id}: {data}")

    async def run_dataset(self, dataset_id: str, inputs: list[dict]) -> tuple[str, list[dict]]:
        snapshot_id = await self.trigger_dataset(dataset_id, inputs)
        await self.wait_for_snapshot(snapshot_id)
        return snapshot_id, await self.download_snapshot(snapshot_id)

    async def _request_json(self, method: str, path: str, **kwargs: Any) -> Any:
        url = f"{self.base_url}{path}"
        retry_statuses = {429, 500, 502, 503, 504}
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            last_error: Exception | None = None
            for attempt in range(self.retries + 1):
                try:
                    response = await client.request(method, url, headers=self.headers(), **kwargs)
                    if response.status_code in retry_statuses and attempt < self.retries:
                        await asyncio.sleep(2**attempt)
                        continue
                    if response.status_code >= 400:
                        raise BrightDataError(
                            f"Bright Data HTTP {response.status_code}: {response.text[:2000]}"
                        )
                    return response.json()
                except (httpx.TimeoutException, httpx.TransportError) as exc:
                    last_error = exc
                    if attempt >= self.retries:
                        break
                    await asyncio.sleep(2**attempt)
            raise BrightDataError(f"Bright Data request failed after retries: {last_error}")


def _extract_snapshot_id(data: Any) -> Optional[str]:
    if not isinstance(data, dict):
        return None
    for key in ("snapshot_id", "snapshot", "id"):
        value = data.get(key)
        if isinstance(value, str) and value:
            return value
    nested = data.get("data")
    if isinstance(nested, dict):
        return _extract_snapshot_id(nested)
    return None


def _normalize_status(progress: dict[str, Any]) -> str:
    for key in ("status", "state", "snapshot_status"):
        value = progress.get(key)
        if isinstance(value, str):
            return value.lower().strip()
    return ""


def _extract_snapshot_items(data: Any) -> Optional[list[dict]]:
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if isinstance(data, dict):
        for key in ("data", "results", "items", "input"):
            value = data.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
    return None


def _looks_like_schema_error(message: str) -> bool:
    lowered = message.lower()
    return any(term in lowered for term in ("schema", "payload", "body", "input", "invalid"))
