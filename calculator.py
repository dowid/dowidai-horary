"""Resolve a chart instant without any account, AI or database dependency."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field


class ChartInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    city_id: str = Field(min_length=1, max_length=20)
    language: str
    moment: str | None = Field(default=None, max_length=19)
    clock: Literal['city', 'utc'] = 'city'


def check_instant(value):
    if value.tzinfo is None or not 1899 <= value.year <= 2101:
        raise HTTPException(422, 'invalid_time')
    result = value.astimezone(timezone.utc)
    if not 1900 <= result.year <= 2100:
        raise HTTPException(422, 'invalid_time')
    return result.replace(microsecond=0)


def resolve(body, city):
    if body.moment is None:
        return datetime.now(timezone.utc).replace(microsecond=0)
    try:
        wall = datetime.fromisoformat(body.moment)
    except ValueError:
        raise HTTPException(422, 'invalid_time')
    if wall.tzinfo or 'T' not in body.moment or not 1900 <= wall.year <= 2100:
        raise HTTPException(422, 'invalid_time')
    zone = timezone.utc if body.clock == 'utc' else ZoneInfo(city['timezone'])
    instants = {wall.replace(tzinfo=zone, fold=fold).astimezone(timezone.utc) for fold in (0, 1)}
    valid = [v for v in instants if v.astimezone(zone).replace(tzinfo=None) == wall]
    # Both the spring gap and repeated autumn hour need an explicit UTC input.
    if len(valid) != 1:
        raise HTTPException(422, 'dst')
    return check_instant(valid[0])
