from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl


class TargetOut(BaseModel):
    id: int
    url: str
    name: str
    is_active: bool
    last_status: str | None
    last_latency_ms: float | None
    last_status_code: int | None
    updated_at: datetime | None

    model_config = {"from_attributes": True}


class TargetCreate(BaseModel):
    url: HttpUrl
    name: str = Field(min_length=1, max_length=255)


class CheckOut(BaseModel):
    id: int
    target_id: int
    ok: bool
    status_code: int | None
    latency_ms: float | None
    error: str | None
    checked_at: datetime

    model_config = {"from_attributes": True}


class SummaryOut(BaseModel):
    total_targets: int
    up: int
    down: int
    unknown: int
    p50_latency_ms: float | None
    p95_latency_ms: float | None
    checks_last_hour: int
