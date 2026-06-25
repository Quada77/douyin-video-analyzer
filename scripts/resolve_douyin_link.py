#!/usr/bin/env python3
"""Resolve Douyin share text or URLs into a final URL and likely video ID."""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request


URL_RE = re.compile(r"https?://[^\s]+", re.I)
VIDEO_ID_RE = re.compile(r"/(?:video|note)/(\d+)")
TRAILING_PUNCT = ".,!?;:)\\\"]}'" + "".join(chr(c) for c in (65292, 12290, 65281, 65311, 65289))
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
    ),
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def first_url(text: str) -> str | None:
    match = URL_RE.search(text)
    if not match:
        return None
    return match.group(0).rstrip(TRAILING_PUNCT)


def resolve(url: str, max_hops: int = 8) -> tuple[str, list[str]]:
    opener = urllib.request.build_opener(NoRedirect)
    hops: list[str] = []
    current = url
    for _ in range(max_hops):
        hops.append(current)
        request = urllib.request.Request(current, headers=HEADERS, method="GET")
        try:
            with opener.open(request, timeout=20) as response:
                final = response.geturl()
                if final != current:
                    current = urllib.parse.urljoin(current, final)
                    continue
                return current, hops
        except urllib.error.HTTPError as exc:
            if exc.code in {301, 302, 303, 307, 308} and exc.headers.get("Location"):
                current = urllib.parse.urljoin(current, exc.headers["Location"])
                continue
            return current, hops
        except urllib.error.URLError:
            return current, hops
    return current, hops


def video_id(url: str) -> str | None:
    match = VIDEO_ID_RE.search(urllib.parse.urlparse(url).path)
    return match.group(1) if match else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Douyin share text or URL")
    args = parser.parse_args()

    url = first_url(args.input)
    if not url:
        print(json.dumps({"ok": False, "error": "no URL found"}, ensure_ascii=False))
        return 2

    final_url, hops = resolve(url)
    result = {
        "ok": True,
        "input_url": url,
        "resolved_url": final_url,
        "video_id": video_id(final_url),
        "redirect_hops": hops,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
