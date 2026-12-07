"""Exercise the local JSON protocol in a fresh process for every turn."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


class LabContextTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name) / 'state'

    def turn(self, **payload):
        return subprocess.run(
            [sys.executable, '-m', 'hermes_soul.lab_context'],
            env={**os.environ, 'IRIS_LAB_STATE': str(self.state)},
            input=json.dumps(payload), text=True, capture_output=True, timeout=10,
        )

    def test_private_bounded_london_context(self):
        message = 'Private text that must not appear in the context or database.'
        result = self.turn(message=message, now=1719835200)
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(set(output), {'context', 'seconds_since_previous_turn'})
        self.assertIsNone(output['seconds_since_previous_turn'])
        context = output['context']
        for cue in ('13:00 BST', 'Mood:', 'Energy:', 'Curiosity:'):
            self.assertIn(cue, context)
        self.assertLessEqual(len(context), 240)
        self.assertNotIn(message, context)
        with sqlite3.connect(self.state / 'state.sqlite') as db:
            self.assertNotIn(message, ''.join(db.iterdump()))

    def test_persisted_elapsed_time(self):
        first = self.turn(message='Hello', now=1719835200)
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.turn(message='I am back', now=1719838800)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn('14:00 BST', json.loads(second.stdout)['context'])
        self.assertEqual(json.loads(second.stdout)['seconds_since_previous_turn'], 3600)
