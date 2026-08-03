import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Check, Target
from app.queue import enqueue_target_ids, queue_depth
from app.schemas import CheckOut, SummaryOut, TargetCreate, TargetOut

router = APIRouter(prefix="/api")

# Simple in-memory rate limit: IP -> list of timestamps
_suggest_hits: dict[str, list[float]] = defaultdict(list)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def _percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((pct / 100) * (len(ordered) - 1)))))
    return ordered[idx]


@router.get("/targets", response_model=list[TargetOut])
def list_targets(db: Session = Depends(get_db)) -> list[Target]:
    return list(db.scalars(select(Target).order_by(Target.name)).all())


@router.get("/targets/{target_id}", response_model=TargetOut)
def get_target(target_id: int, db: Session = Depends(get_db)) -> Target:
    target = db.get(Target, target_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Target not found")
    return target


@router.get("/targets/{target_id}/checks", response_model=list[CheckOut])
def list_checks(
    target_id: int,
    limit: int = 100,
    db: Session = Depends(get_db),
) -> list[Check]:
    target = db.get(Target, target_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Target not found")
    limit = max(1, min(limit, 500))
    return list(
        db.scalars(
            select(Check)
            .where(Check.target_id == target_id)
            .order_by(Check.checked_at.desc())
            .limit(limit)
        ).all()
    )


@router.post("/targets", response_model=TargetOut, status_code=status.HTTP_201_CREATED)
def suggest_target(
    payload: TargetCreate,
    request: Request,
    db: Session = Depends(get_db),
) -> Target:
    ip = _client_ip(request)
    now = time.time()
    window = 3600.0
    hits = [t for t in _suggest_hits[ip] if now - t < window]
    if len(hits) >= settings.suggest_rate_limit_per_hour:
        raise HTTPException(status_code=429, detail="Rate limit exceeded; try again later")
    hits.append(now)
    _suggest_hits[ip] = hits

    url = str(payload.url).rstrip("/")
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise HTTPException(status_code=400, detail="Invalid URL")

    existing = db.scalar(select(Target).where(Target.url == url))
    if existing is not None:
        raise HTTPException(status_code=409, detail="URL already monitored")

    name = payload.name.strip() or parsed.netloc
    target = Target(url=url, name=name, is_active=True, last_status="unknown")
    db.add(target)
    db.commit()
    db.refresh(target)
    enqueue_target_ids([target.id])
    return target


@router.get("/summary", response_model=SummaryOut)
def summary(db: Session = Depends(get_db)) -> SummaryOut:
    targets = list(db.scalars(select(Target).where(Target.is_active.is_(True))).all())
    up = sum(1 for t in targets if t.last_status == "up")
    down = sum(1 for t in targets if t.last_status == "down")
    unknown = sum(1 for t in targets if t.last_status not in ("up", "down"))

    latencies = [t.last_latency_ms for t in targets if t.last_latency_ms is not None]
    since = datetime.now(timezone.utc) - timedelta(hours=1)
    checks_last_hour = db.scalar(
        select(func.count()).select_from(Check).where(Check.checked_at >= since)
    ) or 0

    return SummaryOut(
        total_targets=len(targets),
        up=up,
        down=down,
        unknown=unknown,
        p50_latency_ms=_percentile(latencies, 50),
        p95_latency_ms=_percentile(latencies, 95),
        checks_last_hour=int(checks_last_hour),
    )


@router.post("/admin/enqueue", status_code=status.HTTP_202_ACCEPTED)
def enqueue_all(db: Session = Depends(get_db)) -> dict:
    ids = list(db.scalars(select(Target.id).where(Target.is_active.is_(True))).all())
    count = enqueue_target_ids(ids)
    return {"enqueued": count, "queue_depth": queue_depth()}


@router.post("/admin/prune", status_code=status.HTTP_200_OK)
def prune_checks(db: Session = Depends(get_db)) -> dict:
    cutoff = datetime.now(timezone.utc) - timedelta(days=settings.prune_days)
    result = db.execute(delete(Check).where(Check.checked_at < cutoff))
    db.commit()
    return {"deleted": result.rowcount or 0, "cutoff": cutoff.isoformat()}


@router.get("/queue")
def get_queue_stats() -> dict:
    return {"depth": queue_depth()}
