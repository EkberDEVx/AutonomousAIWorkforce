class BrowserAdapter:
    def __init__(self, domain_allowlist: list[str] | None = None) -> None:
        self.domain_allowlist = tuple(domain_allowlist or [])

    async def navigate(self, input: dict[str, object]) -> dict[str, object]:
        url = str(input["url"])
        try:
            from urllib.parse import urlparse
            import httpx
        except ImportError as error:
            raise RuntimeError("Browser dependencies unavailable") from error

        parsed = urlparse(url)
        if parsed.scheme not in ("https", "http"):
            raise PermissionError("Only HTTP(S) browser navigation is allowed")
        if not any(parsed.hostname == allowed or parsed.hostname.endswith("." + allowed) for allowed in self.domain_allowlist):
            raise PermissionError("Domain is not allowlisted")
        try:
            response = await httpx.AsyncClient(follow_redirects=False, timeout=10).get(url)
        except httpx.HTTPError as error:
            raise RuntimeError(f"Browser navigation failed: {error}") from error
        if response.is_redirect:
            raise PermissionError("Redirects require explicit allowlist validation")
        return {"url": str(response.url), "status": response.status_code, "content_type": response.headers.get("content-type", "")}
