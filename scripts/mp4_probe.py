#!/usr/bin/env python3
"""Probe MP4 track handlers without external dependencies."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


CONTAINERS = {"moov", "trak", "mdia", "minf", "stbl", "edts", "udta", "meta"}


def read_box_size(data: bytes, offset: int, end: int) -> tuple[int, int, str] | None:
    if offset + 8 > end:
        return None
    size = int.from_bytes(data[offset : offset + 4], "big")
    box_type = data[offset + 4 : offset + 8].decode("latin1", errors="replace")
    header = 8
    if size == 1:
        if offset + 16 > end:
            return None
        size = int.from_bytes(data[offset + 8 : offset + 16], "big")
        header = 16
    if size < header or offset + size > end:
        return None
    return size, header, box_type


def walk(data: bytes, start: int, end: int, path: str, handlers: list[dict]) -> None:
    offset = start
    while offset + 8 <= end:
        box = read_box_size(data, offset, end)
        if not box:
            break
        size, header, box_type = box
        box_path = f"{path}/{box_type}"

        if box_type == "hdlr":
            handler_start = offset + header + 8
            handler_type = data[handler_start : handler_start + 4].decode(
                "latin1", errors="replace"
            )
            name_start = offset + header + 24
            name = (
                data[name_start : offset + size]
                .split(b"\0", 1)[0]
                .decode("utf-8", errors="replace")
            )
            handlers.append({"path": box_path, "handler_type": handler_type, "name": name})

        if box_type in CONTAINERS:
            child_start = offset + header + (4 if box_type == "meta" else 0)
            walk(data, child_start, offset + size, box_path, handlers)

        offset += size


def probe(path: Path) -> dict:
    data = path.read_bytes()
    handlers: list[dict] = []
    walk(data, 0, len(data), "", handlers)
    return {
        "file": str(path),
        "size_bytes": path.stat().st_size,
        "handlers": handlers,
        "has_audio": any(item["handler_type"] == "soun" for item in handlers),
        "has_video": any(item["handler_type"] == "vide" for item in handlers),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mp4", type=Path)
    args = parser.parse_args()
    if not args.mp4.exists():
        print(json.dumps({"ok": False, "error": "file not found"}, ensure_ascii=False))
        return 2
    result = {"ok": True, **probe(args.mp4)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
