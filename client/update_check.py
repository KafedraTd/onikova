"""Проверка обновлений через GitHub Releases."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Optional

import httpx

from shared.version import APP_VERSION, GITHUB_OWNER, GITHUB_REPO, RELEASE_ASSET_PREFIX


@dataclass
class UpdateInfo:
    current: str
    latest: str
    available: bool
    release_url: str = ""
    download_url: str = ""
    notes: str = ""
    tag: str = ""
    error: str = ""


def _normalize(version: str) -> tuple[int, ...]:
    text = (version or "").strip().lstrip("vV")
    parts = re.findall(r"\d+", text)
    if not parts:
        return (0,)
    return tuple(int(p) for p in parts)


def is_newer(latest: str, current: str) -> bool:
    a = _normalize(latest)
    b = _normalize(current)
    n = max(len(a), len(b))
    a += (0,) * (n - len(a))
    b += (0,) * (n - len(b))
    return a > b


def check_for_updates(
    *,
    timeout: float = 8.0,
    token: Optional[str] = None,
) -> UpdateInfo:
    """Сверяет APP_VERSION с latest GitHub Release (не prerelease/draft)."""
    current = APP_VERSION
    info = UpdateInfo(current=current, latest=current, available=False)
    url = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/releases/latest"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"KSY-Manager/{current}",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    tok = (token or os.environ.get("KSY_GITHUB_TOKEN") or "").strip()
    if tok:
        headers["Authorization"] = f"Bearer {tok}"

    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            resp = client.get(url, headers=headers)
            if resp.status_code == 404:
                info.error = (
                    "Релизов ещё нет или репозиторий недоступен без токена "
                    f"({GITHUB_OWNER}/{GITHUB_REPO})."
                )
                return info
            if resp.status_code == 401:
                info.error = "Нет доступа к репозиторию. Для приватного repo нужен GitHub token."
                return info
            resp.raise_for_status()
            data = resp.json()
    except Exception as exc:
        info.error = f"Не удалось проверить обновления: {exc}"
        return info

    tag = str(data.get("tag_name") or "")
    latest = tag.lstrip("vV") or current
    info.tag = tag
    info.latest = latest
    info.release_url = str(data.get("html_url") or "")
    info.notes = str(data.get("body") or "")[:2000]
    info.available = is_newer(latest, current)

    assets = data.get("assets") or []
    download = ""
    for asset in assets:
        name = str(asset.get("name") or "")
        if name.startswith(RELEASE_ASSET_PREFIX) and name.lower().endswith(".zip"):
            download = str(asset.get("browser_download_url") or "")
            break
    if not download and assets:
        # fallback: первый zip
        for asset in assets:
            name = str(asset.get("name") or "")
            if name.lower().endswith(".zip"):
                download = str(asset.get("browser_download_url") or "")
                break
    info.download_url = download
    return info
