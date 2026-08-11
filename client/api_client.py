from __future__ import annotations

import json
from typing import Any, Optional

import httpx

from client.config import load_config


class ApiError(Exception):
    def __init__(self, message: str, status_code: int = 0):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class ApiClient:
    def __init__(self, base_url: Optional[str] = None, token: Optional[str] = None):
        cfg = load_config()
        self.base_url = (base_url or cfg.server_url).rstrip("/")
        self.token = token
        self._client = httpx.Client(timeout=30.0)

    def set_token(self, token: Optional[str]) -> None:
        self.token = token

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _handle(self, resp: httpx.Response) -> Any:
        if resp.status_code >= 400:
            detail = resp.text
            try:
                data = resp.json()
                detail = data.get("detail", detail)
                if isinstance(detail, list):
                    detail = "; ".join(str(x) for x in detail)
            except Exception:
                pass
            raise ApiError(str(detail), resp.status_code)
        if resp.status_code == 204 or not resp.content:
            return None
        return resp.json()

    def get(self, path: str, params: Optional[dict] = None) -> Any:
        resp = self._client.get(f"{self.base_url}{path}", headers=self._headers(), params=params)
        return self._handle(resp)

    def post(self, path: str, json_body: Any = None, data: Any = None, files: Any = None) -> Any:
        resp = self._client.post(
            f"{self.base_url}{path}",
            headers=self._headers(),
            json=json_body,
            data=data,
            files=files,
        )
        return self._handle(resp)

    def put(self, path: str, json_body: Any = None) -> Any:
        resp = self._client.put(f"{self.base_url}{path}", headers=self._headers(), json=json_body)
        return self._handle(resp)

    def delete(self, path: str) -> Any:
        resp = self._client.delete(f"{self.base_url}{path}", headers=self._headers())
        return self._handle(resp)

    def login(self, username: str, password: str) -> str:
        data = self.post("/api/auth/login-json", json_body={"username": username, "password": password})
        self.token = data["access_token"]
        return self.token

    def me(self) -> dict:
        return self.get("/api/auth/me")

    def health(self) -> dict:
        return self.get("/api/health")

    def list_with_filters(
        self,
        path: str,
        q: str = "",
        sort_by: str = "",
        sort_dir: str = "desc",
        year: Optional[int] = None,
        month: Optional[int] = None,
        day: Optional[int] = None,
        column_filters: Optional[dict] = None,
    ) -> list:
        params: dict[str, Any] = {"sort_dir": sort_dir}
        if q:
            params["q"] = q
        if sort_by:
            params["sort_by"] = sort_by
        if year is not None:
            params["year"] = year
        if month is not None:
            params["month"] = month
        if day is not None:
            params["day"] = day
        if column_filters:
            params["filters"] = json.dumps(column_filters, ensure_ascii=False)
        return self.get(path, params=params) or []

    def close(self) -> None:
        self._client.close()