# Iris Lab private text trial

From the lab checkout on the Hermes host:

```sh
scripts/iris-lab-chat --port 11434 --model YOUR_LOCAL_MODEL_ID
```

Use the port and exact model ID of a **trusted local OpenAI-compatible** endpoint already running on `127.0.0.1`. The numbers and model above are examples, not discovery or defaults. Requests go to `/v1/chat/completions`; no auth header is forwarded. Nothing is sent to Telegram or Discord. Type `/quit` to exit. `--without-behaviour` gives a plain Hermes comparison; `--disposable` gives a fresh behaviour store removed on exit. Normal mode retains numerical state and last contact under `runtime/behaviour-state` in the lab profile. The lab does not persist the live transcript outside the disposable sandbox. The selected model server may retain its own logs.

The launcher uses the current host's Linux Bubblewrap, the lab's Python 3.12 environment, and pinned Hermes sources staged in the lab's `runtime/hermes-pinned` from Hermes commit `a428f5344f777ccafe389c79d5b09384abef1437`. The existing Hermes runtime dependencies are read-only. The launcher owns the sandbox environment and its private profile, rather than loading the multiplexed gateway profile or default auth. Its only model route is a per-process Unix socket broker to the selected loopback port. No worker, network adapters, native tools, provider secrets or production transcripts are needed for this trial. Put synthetic persona text in lab-only `runtime/iris-persona.md`, not Git.

After a reply, type `/state` to see the last behaviour cue attached to the model's system prompt. This makes no model call and does not advance the relationship or reset last contact. It confirms the input, not that the model followed it. In `--without-behaviour` mode it reports that the layer is off. The cue distinguishes the gap before you opened the current chat from the gap between turns. Common standalone questions such as “How long has it been since we last spoke?” get a locally calculated answer for the pre-chat gap, without asking the model to guess.

The private adapter uses persistent upstream affect dynamics, including relationship decay, and adds a brief English cue to the ephemeral system prompt. Local time defaults to `Europe/London`; the general Soul application accepts a top-level `timezone` IANA name (`sleep_schedule.timezone` remains a compatibility fallback). Local timestamps, calendar policies and circadian phase share that zone; elapsed time remains based on UTC instants. This trial uses the numerical mood/relationship state, not the upstream worker's memory, commitment and proactive outreach features.

Run `sh ~/.hermes/profiles/iris-lab/runtime/offline-tests.sh` for the network-isolated suite. Run `/usr/bin/python3 -m unittest discover -s tests -p test_first_chat_launcher.py` on the host for a two-turn end-to-end wire check against a disposable synthetic endpoint. That fixture does not establish model quality.
