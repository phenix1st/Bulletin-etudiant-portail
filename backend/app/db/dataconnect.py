from typing import Any

import httpx

from app.core.config import get_settings

settings = get_settings()


class DataConnectClient:
    """Trusted backend client for Firebase Data Connect GraphQL operations."""

    def __init__(self, endpoint: str | None = None) -> None:
        self.endpoint = endpoint or settings.firebase_data_connect_endpoint

    async def execute(
        self,
        query: str,
        variables: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"query": query}
        if variables is not None:
            payload["variables"] = variables

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                self.endpoint,
                json=payload,
                headers=headers or {},
            )
            response.raise_for_status()
            body = response.json()
            if "errors" in body and body["errors"]:
                raise RuntimeError(f"Data Connect GraphQL error: {body['errors']}")
            return body.get("data", {})


dataconnect_client = DataConnectClient()
