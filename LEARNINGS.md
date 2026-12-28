# Learnings

- L-001 `login-limit-429` (2026-12-28): Navidrome refuses a sixth login within 20 seconds with HTTP 429. Sign in once per run, reuse the token, and wait 21 seconds on a 429.
- L-002 `serve-needs-admin-with-paths` (2026-12-28): `tailscale serve` to a plain port answered "401 Unauthorized: must be a Windows local admin to serve a path" because the PC's serve config already held folder shares. Do it in the same elevated step as the firewall rule.
- L-003 `uac-prompt-expires` (2026-12-28): an unanswered Windows permission prompt ends with the same "canceled by the user" error as a click on No. Tell the user before raising it, and do not raise it again unasked.
- L-004 `audio-folder-is-not-music` (2026-12-28): a folder called Audio held podcasts, radio plays, comedy and nature sounds beside the music. Survey first and add the music subfolders as separate libraries.
- L-005 `album-m3u-floods-playlists` (2026-12-28): on an 84,000-track library, Navidrome's default import made 553 playlists out of album `.m3u` files. Switch it off before the first scan. Playlists already imported stay until they are deleted; deleting them in the server does not touch the files.
- L-006 `tailscale-in-rule` (2026-12-28): Tailscale for Windows 1.104.5 adds its own inbound firewall rule (`Tailscale-In`) for the PC's Tailscale address, any program, so a server bound to that address needs no admin step. Found after two permission prompts expired because the user was away from the PC.
