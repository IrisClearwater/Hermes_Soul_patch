"""Private local behaviour context; no model, adapters or transcript storage."""
from datetime import datetime
import json
import math
import os
import sys
import time

from .contact import Contact
from .dynamics import Dynamics
from .store import Store
from .timezones import configured_zone


def context(message, state, now=None):
    if not isinstance(message, str) or not message.strip():
        raise ValueError("A non-empty message is required")
    now = time.time() if now is None else float(now)
    if not math.isfinite(now) or now <= 0:
        raise ValueError("Invalid timestamp")
    config = {"timezone": os.environ.get("IRIS_LAB_TIMEZONE", "Europe/London"),
              "sleep_schedule": {"enabled": True, "start": "00:00", "end": "08:00"}}
    zone = configured_zone(config)
    store = Store(state, zone=zone)
    try:
        dynamics = Dynamics(store, config)
        contact = Contact(store, config, dynamics)
        last = contact.last_user_at()
        now = max(last, now)
        hours = (now - last) / 3600 if last else 0
        waking = contact.waking_seconds(last, now) / 3600 if last else 0
        dynamics.on_owner_message(message, now=now, waking_gap_hours=waking, unanswered=0)
        store.set("last_user_at", now)
        snap = dynamics.snapshot(dynamics.raw_state(now))
        clock = datetime.fromtimestamp(now, zone).strftime("%a %d %b, %H:%M %Z")
        def label(key):
            return snap[key].replace("_", " ")
        gap = f"Last contact {hours:.1f}h ago." if last else "First contact."
        return (f"Local time: {clock}. {gap} Mood: {label('mood_band')}. "
                f"Energy: {label('energy_band')}. Curiosity: {label('curiosity_band')}. "
                f"Relationship: {snap['phase']}. Let these subtly inform tone.")
    finally:
        store.close()


def main():
    request = json.load(sys.stdin)
    print(json.dumps({"context": context(request["message"], os.environ["IRIS_LAB_STATE"], request.get("now"))}))


if __name__ == "__main__":
    main()
