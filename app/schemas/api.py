from __future__ import annotations


def parse_pagination(args) -> tuple[int, int]:
    page = int(args.get("page", 1) or 1)
    page_size = int(args.get("page_size", 10) or 10)
    return page, page_size
