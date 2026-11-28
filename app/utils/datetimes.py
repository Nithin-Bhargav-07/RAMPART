"""Datetime helpers ensuring API timestamps always carry an explicit UTC offset.

SQLite does not preserve timezone information, so datetimes written as UTC come
back naive when a record is loaded. Serializing a naive datetime produces an ISO
string such as ``2026-11-20T06:41:12`` with no offset, which browsers then
interpret as *local* time and shift by the viewer's UTC offset.

Response schemas annotate timestamp fields with :data:`UtcDateTime` so every
emitted timestamp is explicitly UTC (``...Z`` or ``+00:00``).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Any

from pydantic import BeforeValidator


def ensure_utc(value: Any) -> Any:
    """Treat naive datetimes as UTC and normalize aware datetimes to UTC."""
    if not isinstance(value, datetime):
        return value
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


#: ``datetime`` field type that guarantees an explicit UTC offset in responses.
UtcDateTime = Annotated[datetime, BeforeValidator(ensure_utc)]
