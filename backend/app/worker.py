"""Worker process: claims jobs from the SQLite queue and runs them.

GPU jobs (separation, lyric alignment) run on a single thread so only one
model occupies the GPU at a time; CPU jobs (scans) run in a small pool (D2).
Also hosts the periodic auto-scan scheduler (task 7.7) - it re-reads the
settings every tick, so interval changes apply without a restart.
"""
import logging
import threading
import time

from . import config, dao, db, gpu, jobqueue

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("karao.worker")

POLL_SECONDS = 2
SCHEDULER_TICK_SECONDS = 20


def _handlers() -> dict:
    from . import lyrics, scanner, separation
    return {
        "scan": scanner.run_scan,
        "separate": separation.run_separation,
        "lyrics": lyrics.run_lyrics,
    }


def _run_job(job: dict, handlers: dict) -> None:
    handler = handlers.get(job["type"])
    if handler is None:
        jobqueue.finish(job["id"], "failed", error=f"unknown job type {job['type']}")
        return

    def progress(fraction: float, message: str | None = None) -> None:
        jobqueue.update_progress(job["id"], fraction, message)

    log.info("job %s (%s) started", job["id"], job["type"])
    try:
        message = handler(job, progress)
        jobqueue.finish(job["id"], "succeeded", message=message)
        log.info("job %s (%s) succeeded: %s", job["id"], job["type"], message)
    except Exception as exc:
        log.exception("job %s (%s) failed", job["id"], job["type"])
        jobqueue.finish(job["id"], "failed", error=str(exc))


def _worker_loop(kind: str, handlers: dict) -> None:
    while True:
        job = jobqueue.claim(kind)
        if job is None:
            time.sleep(POLL_SECONDS)
            continue
        _run_job(job, handlers)


def _last_scan_time() -> float:
    conn = db.connect()
    try:
        row = conn.execute(
            "SELECT MAX(created_at) AS t FROM jobs WHERE type = 'scan'"
        ).fetchone()
        return row["t"] or 0.0
    finally:
        conn.close()


def _scheduler_loop() -> None:
    """Enqueue auto-scans per the persisted interval setting."""
    while True:
        try:
            settings = dao.get_settings()
            enabled = settings.get("auto_scan_enabled", "true").lower() == "true"
            interval_min = float(settings.get("auto_scan_interval_minutes", "60"))
            if enabled and interval_min > 0:
                if time.time() - _last_scan_time() >= interval_min * 60:
                    if jobqueue.enqueue("scan", kind="cpu", priority=50) is not None:
                        log.info("auto-scan enqueued (interval %.0f min)", interval_min)
        except Exception:
            log.exception("scheduler tick failed")
        time.sleep(SCHEDULER_TICK_SECONDS)


def main() -> None:
    db.init_db()
    device = gpu.device()  # logs a warning + falls back when no GPU (task 1.5)
    log.info("worker starting on device=%s input=%s output=%s",
             device, config.INPUT_DIR, config.OUTPUT_DIR)

    requeued = jobqueue.requeue_stuck_running()
    if requeued:
        log.info("requeued %d job(s) left running by a previous worker", requeued)

    handlers = _handlers()
    threads = [
        threading.Thread(target=_worker_loop, args=("gpu", handlers),
                         name="gpu-worker", daemon=True),
        threading.Thread(target=_scheduler_loop, name="scheduler", daemon=True),
    ]
    for i in range(config.CPU_WORKERS):
        threads.append(threading.Thread(target=_worker_loop, args=("cpu", handlers),
                                        name=f"cpu-worker-{i}", daemon=True))
    for t in threads:
        t.start()
    while True:  # keep the main thread alive
        time.sleep(60)


if __name__ == "__main__":
    main()
