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


def next_daily(previous, now, daily_at, tz):
    day = previous.astimezone(ZoneInfo(tz)).date()
    moment = previous
    while moment <= now or moment <= previous:
        day += timedelta(days=1)
        moment = on_day(day, daily_at, tz)
    return moment


def next_interval(previous, now, every):
    """The first time on the grid previous + n * every that is later than now."""
    return previous + every * ((now - previous) // every + 1)


def next_slot(job, now):
    if job.every is not None:
        return next_interval(job.scheduled_for, now, job.every)
    return next_daily(job.scheduled_for, now, job.daily_at, job.tz)
