# Handoff

0.1.5, 2027-01-02 (0.1.4 and 0.1.5 change documentation only). The engine passed its offline tests and a full trial on a throwaway server (install, setup, library, status, playlist import, upgrade, stop).

Open:
- `access --home --run` works end to end. There is no command yet to remove or move a Tailscale address; that takes `tailscale serve --https=PORT off` as admin.
- `--tailnet-direct` after a reboot: if Tailscale connects later than the logon task runs, the server cannot bind. The task's three retries should cover it; not tested.
- Casting to a real speaker is untested.
- WPL playlists are not read, only M3U.
- No macOS or Linux support.
- No command makes shares or lists their no-login pages; the id is the `sid` field in a stream link's token.
- No command hands the login to a phone. Lesson L-008 `login-for-a-phone-away-from-the-pc` has what was tried.
