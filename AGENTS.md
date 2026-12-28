# streamwright

Agent plugin: one skill (`skills/streamwright/SKILL.md`) and one stdlib engine (`skills/streamwright/scripts/sw.py`).

- Test: `python tests/test_sw.py` (prints `ok`, offline). After changes to install, setup or the API calls, also run a trial server: a scratch `--root`, another `--port`, `--no-autostart`, then stop it and delete the folder.
- The engine must never write to a music folder, print the password, or open a server whose admin account is unclaimed.
- `access` and `playlist-import` stay dry runs by default.
- Home paths, addresses and logins never go in this repo.
- Research: `RESEARCH.md`. Lessons: `LEARNINGS.md`. State: `ai-docs/HANDOFF.md`.
