"""Inside the network-isolated namespace. Only foreground text is exported."""
import json
import os
from pathlib import Path
import sys
import time
import uuid

sys.path.insert(0, '/hermes')
import httpx
from openai import OpenAI
from run_agent import AIAgent


def main():
    session = 'iris-lab-' + uuid.uuid4().hex
    os.environ['IRIS_PRIVATE_SESSION'] = session
    Path('/private/hermes/config.yaml').write_text('toolsets: []\nmodel: {streaming: false}\n')
    hint_source = Path('/private/lab-context.py')
    hint = None
    if hint_source.is_file():
        import runpy
        hint = runpy.run_path(str(hint_source))['context']
    persona = Path('/persona').read_text()
    url = 'http://127.0.0.1:1/v1'  # no TCP listener; only our UDS client reaches the broker
    class PrivateAgent(AIAgent):
        def _create_openai_client(self, *args, **kwargs):
            return OpenAI(base_url=url, api_key='lab-placeholder', max_retries=0,
                          http_client=httpx.Client(transport=httpx.HTTPTransport(uds='/broker'), timeout=90))

    agent = PrivateAgent(model=sys.argv[1], provider='custom', api_mode='chat_completions',
        base_url=url, api_key='lab-placeholder', enabled_toolsets=[], session_id=session,
        user_id='iris-lab-local', platform='cli', chat_type='dm', skip_memory=True,
        skip_context_files=True, skip_background_review=True, quiet_mode=True,
        max_iterations=1, ephemeral_system_prompt=persona)
    if getattr(agent, "tools", None):
        raise SystemExit('Refusing to chat: Hermes enabled tools.')
    history = []
    last_hint = None
    if sys.stdin.isatty():
        print('Iris Lab · /state shows the last behaviour cue · /quit exits', flush=True)
    while True:
        try:
            message = input('Dom> ' if sys.stdin.isatty() else '')
        except (KeyboardInterrupt, EOFError):
            break
        if message == '/quit': break
        if message == '/state':
            if last_hint is not None:
                status = 'Last model cue: ' + last_hint
            elif hint is None:
                status = 'Behaviour is off for this session.'
            elif history:
                status = 'No behaviour cue was attached to the last turn.'
            else:
                status = 'Behaviour is on. Send a message to generate the first cue.'
            print('Lab:', status, flush=True)
            continue
        if not message.strip(): continue
        start = time.monotonic()
        behaviour = hint(session_id=session, platform='cli', sender_id='iris-lab-local', user_message=message) if hint else None
        last_hint = behaviour['context'] if behaviour else None
        setattr(agent, 'ephemeral_system_prompt', persona + ('\n\n' + last_hint if last_hint else ''))
        outcome = agent.run_conversation(message, conversation_history=history)
        if outcome.get('failed') or not outcome.get('final_response'):
            print('Iris: no model reply; check the selected local endpoint.', outcome.get('error', ''), file=sys.stderr)
            return 1
        reply = outcome['final_response']
        print('Iris:', reply, flush=True)
        history += [{'role':'user','content':message}, {'role':'assistant','content':reply}]
        print(f'Lab turn: {time.monotonic()-start:.2f}s', file=sys.stderr)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
