#!/usr/bin/env python3
"""End-to-end smoke test for the compiled joyeer-site server."""

from __future__ import annotations

import http.client
import socket
import subprocess
import sys
import time
from pathlib import Path


def request(port: int, method: str, path: str, headers: dict[str, str] | None = None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request(method, path, headers=headers or {})
        resp = conn.getresponse()
        body = resp.read()
        return resp.status, dict(resp.getheaders()), body
    finally:
        conn.close()


def pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def wait_for_ready(port: int, proc: subprocess.Popen) -> None:
    deadline = time.monotonic() + 10.0
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"server exited early with code {proc.returncode}")
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                return
        except OSError:
            time.sleep(0.05)
    raise RuntimeError(f"timed out waiting for server on 127.0.0.1:{port}")


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: verify_site.py <path-to-joyeer-site-binary> [specs-dir]", file=sys.stderr)
        return 2

    repo_root = Path(__file__).resolve().parent.parent
    binary = Path(sys.argv[1]).resolve()
    specs_dir = Path(sys.argv[2]).resolve() if len(sys.argv) >= 3 else (repo_root / "specs")
    content_dir = repo_root / "content"
    port = pick_free_port()

    proc = subprocess.Popen(
        [
            str(binary),
            "--content",
            str(content_dir),
            "--specs",
            str(specs_dir),
            "--address",
            "127.0.0.1",
            "--port",
            str(port),
            "--workers",
            "4",
        ],
    )
    try:
        wait_for_ready(port, proc)

        # 1. Health check
        status, _, body = request(port, "GET", "/healthz")
        assert status == 200 and body == b"ok\n", f"/healthz failed: {status} {body!r}"

        # 2. Homepage + recent posts
        status, headers, body = request(port, "GET", "/")
        text = body.decode("utf-8")
        assert status == 200, f"/ failed: {status}"
        sdk = "https://cdn.telemetrydeck.com/websdk/telemetrydeck.min.js"
        tracker = f'<script async src="{sdk}" data-app-id="01D535D6-6A88-4721-A149-EF2CBFCBCC04"></script>'
        assert text.split("</head>")[0].count(tracker) == 1
        policy = headers["Content-Security-Policy"].split("; ")
        assert f"script-src {sdk}" in policy
        assert "connect-src https://nom.telemetrydeck.com" in policy
        assert "Joyeer" in text and "Latest from the Blog" in text and "Building an RDP Server on macOS in Joyeer" in text
        etag = headers.get("ETag")
        assert etag, "missing ETag header on /"

        # 3. ETag 304 Not Modified
        status, _, body = request(port, "GET", "/", {"If-None-Match": etag})
        assert status == 304 and body == b"", f"304 failed: {status}"

        # 4. HEAD request returns empty body with Content-Length
        status, headers, body = request(port, "HEAD", "/")
        assert status == 200 and body == b"" and int(headers.get("Content-Length", "0")) > 0

        # 5. Blog redirect, index, post, and RSS feed
        status, headers, _ = request(port, "GET", "/blog")
        assert status == 301 and headers.get("Location") == "/blog/"

        status, _, body = request(port, "GET", "/blog/")
        text = body.decode("utf-8")
        assert status == 200 and "Building an RDP Server on macOS in Joyeer" in text and "2026-12-24" in text

        status, _, body = request(port, "GET", "/blog/2026-12-24-macos-rdp-server-in-joyeer")
        text = body.decode("utf-8")
        assert status == 200 and "Building an RDP Server on macOS in Joyeer" in text and "Qing Xu" in text and "rdp" in text

        status, headers, body = request(port, "GET", "/feed.xml")
        xml = body.decode("utf-8")
        assert sdk not in xml
        assert status == 200 and "application/rss+xml" in headers.get("Content-Type", "")
        assert "<rss version=\"2.0\">" in xml and "https://joyeer.net/blog/2026-12-24-macos-rdp-server-in-joyeer" in xml

        # 6. Top-level extra page (/about) and static asset (/assets/logo.png)
        status, _, body = request(port, "GET", "/about")
        text = body.decode("utf-8")
        assert status == 200 and "Qing Xu" in text

        status, headers, body = request(port, "GET", "/assets/logo.png")
        assert status == 200 and headers.get("Content-Type") == "image/png" and body[:4] == b"\x89PNG"

        status, headers, body = request(port, "GET", "/assets/windows-rdp-macos.gif")
        assert status == 200 and headers.get("Content-Type") == "image/gif" and body[:6] == b"GIF89a"

        # 7. Specs section + legacy top-level spec redirect (when specs exist)
        if specs_dir.is_dir():
            status, headers, _ = request(port, "GET", "/specs")
            assert status == 301 and headers.get("Location") == "/specs/"

            status, _, body = request(port, "GET", "/specs/")
            text = body.decode("utf-8")
            assert status == 200 and "sidebar" in text

            status, _, body = request(port, "GET", "/specs/00-preamble")
            text = body.decode("utf-8")
            assert status == 200 and "Preamble" in text

            status, headers, _ = request(port, "GET", "/00-preamble.md")
            assert status == 301 and headers.get("Location") == "/specs/00-preamble.md"

        # 8. Path traversal blocked & 404 / 405
        status, _, _ = request(port, "GET", "/../project.toml")
        assert status == 404
        status, _, _ = request(port, "GET", "/does-not-exist")
        assert status == 404
        status, _, _ = request(port, "POST", "/")
        assert status == 405

        print(f"All joyeer.net smoke checks passed on 127.0.0.1:{port}")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
