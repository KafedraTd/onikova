from __future__ import annotations

from calendar import monthrange
from collections import defaultdict
from datetime import date, datetime
from typing import Any, Optional

from sqlalchemy import String, and_, cast, or_
from sqlalchemy.orm import Query

from shared.constants import MONTH_NAMES_RU
from shared.schemas import DateTreeNode


def parse_ddmmyyyy(value: str) -> Optional[date]:
    value = (value or "").strip()
    if not value:
        return None
    for fmt in ("%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def apply_date_filters(query: Query, model: Any, year: Optional[int], month: Optional[int], day: Optional[int]) -> Query:
    col = model.created_at
    if year is None:
        return query
    if month is None:
        start = datetime(year, 1, 1)
        end = datetime(year + 1, 1, 1)
        return query.filter(col >= start, col < end)
    if day is None:
        start = datetime(year, month, 1)
        if month == 12:
            end = datetime(year + 1, 1, 1)
        else:
            end = datetime(year, month + 1, 1)
        return query.filter(col >= start, col < end)
    start = datetime(year, month, day)
    end = datetime(year, month, day, 23, 59, 59, 999999)
    return query.filter(col >= start, col <= end)


def apply_text_search(query: Query, columns: list, q: Optional[str]) -> Query:
    if not q or not q.strip():
        return query
    term = f"%{q.strip()}%"
    clauses = [cast(col, String).like(term) for col in columns]
    return query.filter(or_(*clauses))


def apply_column_filters(query: Query, model: Any, filters: dict[str, str]) -> Query:
    for key, value in (filters or {}).items():
        if not value or not hasattr(model, key):
            continue
        col = getattr(model, key)
        query = query.filter(cast(col, String).like(f"%{value}%"))
    return query


def apply_sort(query: Query, model: Any, sort_by: Optional[str], sort_dir: str = "desc") -> Query:
    if not sort_by or not hasattr(model, sort_by):
        return query.order_by(model.id.desc())
    col = getattr(model, sort_by)
    return query.order_by(col.asc() if sort_dir.lower() == "asc" else col.desc())


def build_date_tree(rows: list[datetime]) -> list[DateTreeNode]:
    """Build year -> month -> day tree from created_at values."""
    counts: dict[int, dict[int, dict[int, int]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    for dt in rows:
        if dt is None:
            continue
        if isinstance(dt, date) and not isinstance(dt, datetime):
            y, m, d = dt.year, dt.month, dt.day
        else:
            y, m, d = dt.year, dt.month, dt.day
        counts[y][m][d] += 1

    years: list[DateTreeNode] = []
    for year in sorted(counts.keys(), reverse=True):
        year_count = sum(sum(days.values()) for days in counts[year].values())
        month_nodes: list[DateTreeNode] = []
        for month in range(1, 13):
            day_map = counts[year].get(month, {})
            month_count = sum(day_map.values())
            day_nodes = [
                DateTreeNode(
                    key=f"{year}-{month:02d}-{day:02d}",
                    label=f"{day:02d}.{month:02d}.{year}",
                    count=cnt,
                    year=year,
                    month=month,
                    day=day,
                )
                for day, cnt in sorted(day_map.items(), reverse=True)
            ]
            month_nodes.append(
                DateTreeNode(
                    key=f"{year}-{month:02d}",
                    label=MONTH_NAMES_RU[month],
                    count=month_count,
                    year=year,
                    month=month,
                    empty=month_count == 0,
                    children=day_nodes,
                )
            )
        years.append(
            DateTreeNode(
                key=str(year),
                label=str(year),
                count=year_count,
                year=year,
                children=month_nodes,
            )
        )
    return years


def model_to_dict(obj: Any, fields: Optional[list[str]] = None) -> dict[str, Any]:
    data = {}
    for col in obj.__table__.columns:
        if fields is not None and col.name not in fields and col.name != "id":
            continue
        data[col.name] = getattr(obj, col.name)
    return data