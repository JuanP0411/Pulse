"""HTTP probe worker — consumes target IDs from Redis and writes check results."""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal, engine
from app.models import Base, Check, Target
from app.queue import dequeue_target_id

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("pulse.worker")


def probe_url(url: str) -> tuple[bool, int | None, float | None, str | None]:
    started = time.perf_counter()
    try:
        with httpx.Client(
            timeout=settings.check_timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": "PulseMonitor/1.0"},
        ) as client:
            response = client.get(url)
            latency_ms = (time.perf_counter() - started) * 1000
            ok = 200 <= response.status_code < 400
            return ok, response.status_code, latency_ms, None
    except Exception as exc:  # noqa: BLE001 — record any probe failure
        latency_ms = (time.perf_counter() - started) * 1000
        return False, None, latency_ms, str(exc)[:500]


def process_target(target_id: int) -> None:
    db: Session = SessionLocal()
    try:
        target = db.get(Target, target_id)
        if target is None or not target.is_active:
            logger.info("Skipping target %s (missing or inactive)", target_id)
            return

        ok, status_code, latency_ms, error = probe_url(target.url)
        now = datetime.now(timezone.utc)
        check = Check(
            target_id=target.id,
            ok=ok,
            status_code=status_code,
            latency_ms=latency_ms,
            error=error,
            checked_at=now,
        )
        db.add(check)
        target.last_status = "up" if ok else "down"
        target.last_latency_ms = latency_ms
        target.last_status_code = status_code
        target.updated_at = now
        db.commit()
        logger.info(
            "Checked %s (%s) ok=%s status=%s latency=%.1fms",
            target.name,
            target.url,
            ok,
            status_code,
            latency_ms or 0,
        )
    except Exception:
        db.rollback()
        logger.exception("Failed processing target %s", target_id)
    finally:
        db.close()


def run_worker() -> None:
    Base.metadata.create_all(bind=engine)
    concurrency = max(1, settings.worker_concurrency)
    logger.info(
        "Pulse worker starting concurrency=%s queue=%s",
        concurrency,
        settings.check_queue_key,
    )

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        while True:
            target_id = dequeue_target_id(timeout=5)
            if target_id is None:
                time.sleep(settings.worker_poll_interval)
                continue
            pool.submit(process_target, target_id)


if __name__ == "__main__":
    run_worker()
