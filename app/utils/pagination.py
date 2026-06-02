from __future__ import annotations

from math import ceil


def paginate(query, page: int, page_size: int):
    page = max(page, 1)
    page_size = max(min(page_size, 50), 1)
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "pages": ceil(total / page_size) if total else 1,
        "items": items,
    }
