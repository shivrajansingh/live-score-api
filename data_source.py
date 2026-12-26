"""Data source abstraction: bundled demo fixtures or a configurable upstream API."""

import json
from urllib.parse import urlsplit

import requests

import demo_data
from errors import NotFoundError, UpstreamError

MAX_UPSTREAM_BYTES = 2 * 1024 * 1024
ALLOWED_SCHEMES = {"http", "https"}
ALLOWED_EVENT_RESOURCES = (
    "incidents",
    "lineups",
    "statistics",
    "h2h",
    "best-players",
    "pregame-form",
    "managers",
    "highlights",
    "meta",
)
USER_AGENT = "LiveScoreAPI/1.0"


def normalize_upstream_url(raw):
    """Validate an upstream base URL and strip trailing slashes.

    Only plain http(s) origins or base paths are accepted. Credentials, query
    strings and fragments are rejected so the URL cannot be abused to smuggle
    configuration or redirect requests elsewhere.
    """
    url = (raw or "").strip().rstrip("/")
    if not url:
        return ""
    parts = urlsplit(url)
    if (
        parts.scheme not in ALLOWED_SCHEMES
        or not parts.netloc
        or parts.username is not None
        or parts.password is not None
        or parts.query
        or parts.fragment
    ):
        raise ValueError(
            "LIVE_SCORE_UPSTREAM_URL must be a plain http(s) base URL without credentials, "
            "query string or fragment."
        )
    return url


class DataSource:
    """Serves bundled demo data by default, or proxies a fixed upstream contract.

    When ``upstream_url`` is configured, requests only ever go to that base URL
    and only along the allow-listed relative paths built below. Callers cannot
    supply arbitrary URLs or paths, which removes the open-proxy/SSRF surface.
    """

    def __init__(self, upstream_url="", upstream_token="", timeout=8.0):
        self.upstream_url = normalize_upstream_url(upstream_url)
        self._upstream_token = (upstream_token or "").strip()
        self.timeout = float(timeout)
        self.mode = "upstream" if self.upstream_url else "demo"

    def _get(self, path):
        headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
        if self._upstream_token:
            headers["Authorization"] = f"Bearer {self._upstream_token}"
        body = bytearray()
        try:
            with requests.get(
                self.upstream_url + path,
                headers=headers,
                timeout=self.timeout,
                stream=True,
                allow_redirects=False,
            ) as response:
                if response.status_code == 404:
                    raise NotFoundError()
                if response.status_code != 200:
                    raise UpstreamError(f"Upstream responded with HTTP {response.status_code}.")
                for chunk in response.iter_content(chunk_size=16384):
                    body.extend(chunk)
                    if len(body) > MAX_UPSTREAM_BYTES:
                        raise UpstreamError("Upstream response exceeded the size limit.")
        except (NotFoundError, UpstreamError):
            raise
        except requests.RequestException:
            raise UpstreamError() from None
        try:
            return json.loads(bytes(body).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise UpstreamError("Upstream returned a response that is not valid JSON.") from None

    def sports(self):
        if self.mode == "demo":
            return {"source": "demo", "sports": demo_data.list_sports()}
        return self._get("/sports")

    def scheduled_events(self, sport, date_str):
        if self.mode == "demo":
            return demo_data.scheduled_events(sport, date_str)
        return self._get(f"/sport/{sport}/scheduled-events/{date_str}")

    def event(self, event_id):
        if self.mode == "demo":
            return demo_data.event_details(event_id)
        return self._get(f"/event/{event_id}")

    def event_resource(self, event_id, resource):
        if resource not in ALLOWED_EVENT_RESOURCES:
            raise NotFoundError("The requested event resource was not found.")
        if self.mode == "demo":
            return demo_data.event_resource(event_id, resource)
        return self._get(f"/event/{event_id}/{resource}")
