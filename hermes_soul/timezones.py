"""One local calendar per runtime, independent of the host timezone."""
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_ZONE = ZoneInfo("Europe/London")


def configured_zone(config):
    schedule = config.get("sleep_schedule") or {}
    name = config.get("timezone", schedule.get("timezone", DEFAULT_ZONE.key))
    try:
        return ZoneInfo(name)
    except (TypeError, ValueError, ZoneInfoNotFoundError) as exc:
        raise ValueError(f"Invalid IANA timezone: {name!r}") from exc
