from __future__ import annotations

import json
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Iterable, Optional

from ..core.utils import parse_next_link


GITHUB_API = "https://api.github.com"


class GitHubAPIError(RuntimeError):
    pass


class GitHubClient:
    """Small GitHub REST API wrapper with pagination and rate-limit handling."""

    def __init__(
        self,
        token: str,
        timeout_seconds: int,
        sleep_seconds: float,
        max_retries: int = 3,
        ignore_proxy: bool = False,
    ) -> None:
        self.token = token
        self.timeout_seconds = timeout_seconds
        self.sleep_seconds = sleep_seconds
        self.max_retries = max_retries
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({})) if ignore_proxy else None

    def get_json(
        self,
        path_or_url: str,
        *,
        params: Optional[dict[str, Any]] = None,
        accept: str = "application/vnd.github+json",
    ) -> tuple[Any, dict[str, str]]:
        url = self._build_url(path_or_url, params)
        headers = {
            "Accept": accept,
            "Authorization": f"Bearer {self.token}",
            "User-Agent": "github-project-screener",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        request = urllib.request.Request(url, headers=headers)

        for attempt in range(1, self.max_retries + 1):
            try:
                if self.opener:
                    response_context = self.opener.open(request, timeout=self.timeout_seconds)
                else:
                    response_context = urllib.request.urlopen(
                        request,
                        timeout=self.timeout_seconds,
                    )
                with response_context as response:
                    body = response.read().decode("utf-8")
                    response_headers = dict(response.headers.items())
                break
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")
                if exc.code in {403, 429, 500, 502, 503, 504} and attempt < self.max_retries:
                    self._sleep_before_retry(attempt, f"HTTP {exc.code}", url)
                    continue
                raise GitHubAPIError(f"GitHub API HTTP {exc.code}: {url}\n{detail}") from exc
            except urllib.error.URLError as exc:
                if attempt < self.max_retries:
                    self._sleep_before_retry(attempt, str(exc.reason), url)
                    continue
                raise GitHubAPIError(self._format_url_error(url, exc)) from exc
        else:
            raise GitHubAPIError(f"GitHub API request failed after retries: {url}")

        if self.sleep_seconds:
            time.sleep(self.sleep_seconds)
        return json.loads(body) if body else None, response_headers

    def _sleep_before_retry(self, attempt: int, reason: str, url: str) -> None:
        delay = min(2 ** (attempt - 1), 8)
        print(
            f"[Retry] GitHub request failed on attempt {attempt}/{self.max_retries}: "
            f"{reason}. Retry in {delay}s. url={url}",
            flush=True,
        )
        time.sleep(delay)

    def _format_url_error(self, url: str, exc: urllib.error.URLError) -> str:
        reason = exc.reason
        message = f"GitHub API request failed after {self.max_retries} attempts: {url}\n{exc}"
        if isinstance(reason, ssl.SSLError) or "WRONG_VERSION_NUMBER" in str(reason):
            message += (
                "\n可能原因：HTTPS/HTTP 代理配置不匹配。请检查 PowerShell 中的 "
                "HTTP_PROXY、HTTPS_PROXY、ALL_PROXY 环境变量；如果代理地址本身是 "
                "http://127.0.0.1:端口，HTTPS_PROXY 也通常应写成同样的 http:// 地址，"
                "不要写成 https://。"
            )
        return message

    def paginate(
        self,
        path: str,
        *,
        params: Optional[dict[str, Any]] = None,
        max_pages: int,
        accept: str = "application/vnd.github+json",
    ) -> Iterable[Any]:
        next_url: Optional[str] = None
        for page in range(1, max_pages + 1):
            page_params = dict(params or {})
            if next_url is None:
                page_params.setdefault("per_page", 100)
                page_params.setdefault("page", page)
                data, headers = self.get_json(path, params=page_params, accept=accept)
            else:
                data, headers = self.get_json(next_url, accept=accept)

            if isinstance(data, dict) and "items" in data:
                items = data["items"]
            else:
                items = data or []
            for item in items:
                yield item

            next_url = parse_next_link(headers.get("Link", ""))
            if not next_url:
                break

    def _build_url(self, path_or_url: str, params: Optional[dict[str, Any]]) -> str:
        if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
            return path_or_url
        url = f"{GITHUB_API}{path_or_url}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        return url
