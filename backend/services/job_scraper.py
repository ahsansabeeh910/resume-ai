"""Safe live Job-URL ingestion service using httpx and stdlib HTMLParser."""

import ipaddress
import re
import socket
from html.parser import HTMLParser
from urllib.parse import urlparse

import httpx


class _CleanTextExtractor(HTMLParser):
    """Strip scripts, styles, nav/footer chrome, and extract readable job text."""

    SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "iframe", "template"}
    BLOCK_TAGS = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "br", "tr", "section", "article"}

    def __init__(self):
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self.title = ""
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs):
        t = tag.lower()
        if t in self.SKIP_TAGS:
            self._skip_depth += 1
        elif t == "title":
            self._in_title = True
        elif self._skip_depth == 0 and t in self.BLOCK_TAGS:
            self._chunks.append("\n")

    def handle_endtag(self, tag: str):
        t = tag.lower()
        if t in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif t == "title":
            self._in_title = False

    def handle_data(self, data: str):
        if self._in_title:
            self.title += data
            return
        if self._skip_depth == 0:
            cleaned = re.sub(r"\s+", " ", data)
            if cleaned.strip():
                self._chunks.append(cleaned)

    def get_text(self) -> str:
        raw = "".join(self._chunks)
        lines = [ln.strip() for ln in raw.splitlines() if len(ln.strip()) >= 2]
        # Collapse consecutive duplicate lines
        deduped: list[str] = []
        for ln in lines:
            if not deduped or deduped[-1] != ln:
                deduped.append(ln)
        return "\n".join(deduped).strip()


def validate_public_http_url(url: str) -> str:
    """Validate URL scheme and block SSRF targets (localhost, private/link-local IPs)."""
    url = (url or "").strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Please provide a valid http:// or https:// job posting URL.")

    hostname = (parsed.hostname or "").lower()
    if not hostname or hostname in {"localhost", "127.0.0.1", "0.0.0.0", "::1"} or hostname.endswith(".local"):
        raise ValueError("Local or private network URLs are not allowed.")

    try:
        ip_obj = ipaddress.ip_address(hostname)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
            raise ValueError("Private or internal IP addresses are not allowed.")
    except ValueError as err:
        # If it's a domain name (not a literal IP), resolve and inspect returned IPs
        if "not allowed" in str(err):
            raise
        try:
            infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
            for _, _, _, _, sockaddr in infos:
                ip_val = ipaddress.ip_address(sockaddr[0])
                if ip_val.is_private or ip_val.is_loopback or ip_val.is_link_local or ip_val.is_reserved:
                    raise ValueError("URL resolves to a restricted private network address.")
        except socket.gaierror as dns_err:
            raise ValueError(f"Could not resolve host '{hostname}'. Please check the URL.") from dns_err

    return url


async def fetch_job_description_from_url(url: str) -> dict:
    """Fetch a public job posting URL and extract clean job description text + title."""
    safe_url = validate_public_http_url(url)

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=12.0) as client:
            resp = await client.get(safe_url, headers=headers)
            if resp.status_code >= 400:
                raise ValueError(
                    f"Could not fetch job page (HTTP {resp.status_code}). "
                    "Some portals block automated fetches; please copy-paste the job description directly."
                )
            content_type = resp.headers.get("content-type", "").lower()
            if "text/html" not in content_type and "text/plain" not in content_type:
                raise ValueError("The URL did not return an HTML or text job posting.")
            body = resp.text[:400_000]
    except httpx.HTTPError as err:
        raise ValueError(f"Network error fetching job URL: {err}") from err

    parser = _CleanTextExtractor()
    parser.feed(body)
    extracted_text = parser.get_text()

    if len(extracted_text) < 80:
        raise ValueError(
            "This job page appears to be heavily JavaScript-rendered or login-walled. "
            "Please paste the job description text directly."
        )

    title = re.sub(r"\s+", " ", parser.title).strip()[:160]
    return {
        "url": safe_url,
        "title": title or urlparse(safe_url).netloc,
        "job_description": extracted_text[:18_000],
        "char_count": min(len(extracted_text), 18_000),
    }
