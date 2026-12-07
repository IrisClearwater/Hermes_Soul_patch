"""Host integration: run explicitly on the configured lab machine."""
import http.server
import json
from pathlib import Path
import subprocess
import threading
import unittest

LAB = Path('/home/dom/.hermes/profiles/iris-lab')
SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/iris-lab-chat'

@unittest.skipUnless((LAB / 'runtime/soul-test-env').is_dir(), 'host-only integration')
class FirstChat(unittest.TestCase):
    def test_chat_wire(self):
        self.assertTrue(SCRIPT.is_file(), 'first-chat launcher missing')
        requests = []
        class Fixture(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                requests.append((self.path, dict(self.headers), json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
                body = json.dumps({'id':'chat-fixture','object':'chat.completion','created':1,'model':'fixture', 'choices':[{'index':0,'message':{'role':'assistant','content':'Synthetic reply.'},'finish_reason':'stop'}], 'usage':{'prompt_tokens':17,'completion_tokens':3,'total_tokens':20}}).encode()
                self.send_response(200)
                self.send_header('Content-Type','application/json')
                self.send_header('Content-Length',str(len(body)))
                self.end_headers(); self.wfile.write(body)
            def log_message(self, *args): pass
        with http.server.HTTPServer(('127.0.0.1', 0), Fixture) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
            try:
                try:
                    proc = subprocess.run([SCRIPT, '--port', str(server.server_port), '--model', 'fixture', '--disposable'], input='/state\nHello there.\n/state\nWhat did I just say?\n/state\nHow long has it been since we last spoke?\n', text=True, capture_output=True, timeout=20, env={'OPENAI_API_KEY':'poison-sentinel','SSH_AUTH_SOCK':'poison-sentinel','GIT_CONFIG_GLOBAL':'poison-sentinel'})
                except subprocess.TimeoutExpired as exc:
                    self.fail(f'Chat timed out: {exc.stdout!r} {exc.stderr!r}; requests={len(requests)}')
            finally:
                server.shutdown(); thread.join()
        self.assertEqual(proc.returncode, 0, f"{proc.stderr} {proc.stdout}; requests={len(requests)}")
        self.assertEqual(proc.stdout.count('Synthetic reply.'), 2, proc.stdout + proc.stderr)
        self.assertIn('Behaviour is on.', proc.stdout)
        cues = [line.removeprefix('Lab: Last model cue: ') for line in proc.stdout.splitlines()
                if line.startswith('Lab: Last model cue: ')]
        self.assertEqual(len(cues), 2)
        self.assertEqual(len(requests), 2)
        for (path, headers, payload), cue in zip(requests, cues, strict=True):
            self.assertTrue(any(m['role'] == 'system' and cue in m['content'] for m in payload['messages']))
            self.assertEqual(path, '/v1/chat/completions')
            self.assertNotIn('Authorization', headers)
            self.assertNotIn('poison-sentinel', str(requests))
            self.assertFalse(payload.get('tools'))
            self.assertEqual(payload['model'], 'fixture')
            self.assertTrue(any(m['role'] == 'system' and 'Local time:' in m['content'] and 'Relationship:' in m['content'] for m in payload['messages']), payload['messages'])
        self.assertIn('Gap before this chat: there was no earlier contact recorded', str(requests[1][2]['messages']))
        self.assertIn('Previous message gap: less than a minute', str(requests[1][2]['messages']))
        self.assertIn('I don’t have any earlier contact recorded for this lab.', proc.stdout)
        self.assertIn('Synthetic reply.', str(requests[1][2]['messages']))
