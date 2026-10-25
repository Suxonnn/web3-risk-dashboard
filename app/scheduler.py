from datetime import datetime, timezone

from apscheduler.schedulers.background import BackgroundScheduler

from app.services.collector import collect_liquidity


def start_scheduler(interval_seconds=60):
    scheduler = BackgroundScheduler(daemon=True)
    scheduler.add_job(
        collect_liquidity,
        "interval",
        seconds=interval_seconds,
        id="collect_liquidity",
        max_instances=1,                          # jangan tumpang tindih
        coalesce=True,                            # lewatkan putaran yang tertunda
        next_run_time=datetime.now(timezone.utc), # jalan sekali langsung saat start
    )
    scheduler.start()
    return scheduler