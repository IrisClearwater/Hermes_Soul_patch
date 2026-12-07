import tempfile
import unittest
from datetime import datetime
from unittest.mock import patch

from hermes_soul.runtime import Runtime
from hermes_soul.schedule import sleep_until


def instant(iso):
    return datetime.fromisoformat(iso).timestamp()


class TimezoneTests(unittest.TestCase):
    def test_calendar_boundaries_follow_profile_not_host(self):
        now = instant('2026-07-01T22:30:00+00:00')
        for extra, name, day, midnight in [
            ({}, 'Europe/London', '2026-07-01', '2026-07-01T00:00:00+01:00'),
            ({'sleep_schedule': {'timezone': 'Asia/Shanghai'}}, 'Asia/Shanghai',
             '2026-07-02', '2026-07-02T00:00:00+08:00'),
            ({'timezone': 'America/New_York', 'sleep_schedule': {'timezone': 'Asia/Shanghai'}},
             'America/New_York', '2026-07-01', '2026-07-01T00:00:00-04:00'),
        ]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as home, patch('time.time', return_value=now):
                rt = Runtime({'home': home, 'interval_seconds': 720, 'mcp_url': 'http://localhost', **extra})
                try:
                    self.assertEqual(rt.social.day_start(now), instant(midnight))
                    rt.store.reserve_call('attention', 1)
                    self.assertEqual(rt.store.budget_usage()['day'], day)
                    self.assertEqual(rt.store.budget_usage()['used'], 1)
                    self.assertEqual(rt.status()['timezone'], name)
                finally:
                    rt.store.close()

    def test_london_sleep_tracks_both_dst_transitions(self):
        cfg = {'sleep_schedule': {'enabled': True, 'start': '22:00', 'end': '08:00'}}
        for start, end in [('2026-03-28T22:00:00+00:00', '2026-03-29T07:00:00+00:00'),
                           ('2026-10-24T21:00:00+00:00', '2026-10-25T08:00:00+00:00')]:
            self.assertEqual(sleep_until(cfg, instant(start)), instant(end))
            self.assertIsNone(sleep_until(cfg, instant(end)))
