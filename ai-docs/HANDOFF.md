# Handoff

0.1.2, 2026-12-28. The engine passed its offline tests and a full trial on a throwaway server (install, setup, library, status, playlist import, upgrade, stop).

Open:
- `access --run` has not been run from end to end; only its printed script was reviewed.
- `--tailnet-direct` after a reboot: if Tailscale connects later than the logon task runs, the server cannot bind. The task's three retries should cover it; not tested.
- Casting to a real speaker is untested.
- WPL playlists are not read, only M3U.
- No macOS or Linux support.
