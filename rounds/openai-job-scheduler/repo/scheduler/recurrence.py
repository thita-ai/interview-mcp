"""When a repeating job runs next."""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo


def parse_time(text):
    hour, minute = text.split(":")
    return time(int(hour), int(minute))


def on_day(day: date, daily_at: str, tz: str):
    """The moment the wall clock in this zone shows the time on this day."""
    local = datetime.combine(day, parse_time(daily_at), tzinfo=ZoneInfo(tz))
    return local.astimezone(timezone.utc)


def first_daily(now, daily_at, tz):
    today = now.astimezone(ZoneInfo(tz)).date()
    moment = on_day(today, daily_at, tz)
    if moment < now:
        moment = on_day(today + timedelta(days=1), daily_at, tz)
    return moment


def next_daily(previous, now):
    moment = previous + timedelta(days=1)
    while moment <= now:
        moment += timedelta(days=1)
    return moment


def next_interval(now, every):
    return now + every


def next_slot(job, now):
    if job.every is not None:
        return next_interval(now, job.every)
    return next_daily(job.scheduled_for, now)
