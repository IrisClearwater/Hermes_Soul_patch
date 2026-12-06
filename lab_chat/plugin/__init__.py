"""One opt-in, private terminal session. Never installed into production."""
import json
import os
import subprocess
import sys


def context(*, session_id='', platform='', sender_id='', parent_session_id='', user_message=None, **_):
    if not (os.environ.get('HERMES_HOME') == '/private/hermes' and
            platform == 'cli' and sender_id == 'iris-lab-local' and not parent_session_id and
            session_id and session_id == os.environ.get('IRIS_PRIVATE_SESSION') and
            isinstance(user_message, str)):
        return None
    try:
        result = subprocess.run(['/behaviour/bin/python', '-B', '-m', 'hermes_soul.lab_context'],
            input=json.dumps({'message': user_message}).encode(), capture_output=True,
            cwd='/soul', env={'HOME':'/private', 'PATH':'/usr/bin', 'IRIS_LAB_STATE':'/state',
                              'PYTHONNOUSERSITE':'1', 'TZ':'Europe/London'}, timeout=3, check=True)
        data = json.loads(result.stdout)
        hint, gap = data['context'], data['seconds_since_previous_turn']
        if isinstance(hint, str) and 0 < len(hint) <= 8192 and (gap is None or type(gap) is int and gap >= 0):
            return data
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        pass
    print('Iris: behaviour unavailable; continuing without it.', file=sys.stderr, flush=True)
    return None


def register(ctx):
    ctx.register_hook('pre_llm_call', context)
