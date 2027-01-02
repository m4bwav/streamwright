---
name: streamwright
description: "Stream the user's own music files from their Windows PC to a phone, tablet, browser or speakers, at home or away: sets up and runs a private Navidrome server with sw.py, adds music folders, opens it to the home network and Tailscale, picks a phone app, rebuilds old M3U playlists. Use on 'stream my music to my phone', 'play my MP3s over Wi-Fi', 'set up a music server', 'set up Navidrome', 'add a folder to my music server', 'import my old playlists', 'my music server is down', 'cast my music to the speakers', 'refresh streamwright'. Not for Spotify, making music (musicwright), or sorting files (media-organizer)."
---

# streamwright

One private music server on the user's PC. `scripts/sw.py` (stdlib, Python 3.11+, Windows) does the mechanical work; run it by absolute path, `-h` on any command. It never changes music files. Everything it makes is under one `--root` folder.

## Set up

1. **Look first.** Is a server already running (port 4533)? Is Tailscale installed? Which folders hold music? `sw.py survey FOLDER...` counts tracks per subfolder. Big "Audio" folders often mix in podcasts, radio, comedy, lectures and nature sounds; those ruin "shuffle everything", so leave them out or ask.
2. **Install.** `sw.py install --root R` downloads Navidrome from its GitHub releases and checks the published SHA-256. Put R on a fast drive with a few GB free, outside any folder that is shared or synced: it holds the password file.
3. **Start.** `sw.py setup --root R --music FOLDER --user NAME` writes the config, starts the server at every logon, and creates the admin account while only this PC can reach it. No admin rights needed. The password goes to `R/login.txt`: point the user there, never print it.
4. **Add folders.** `sw.py library --root R --add "Name" FOLDER`, once per music folder. Folders may not overlap. The scan starts by itself; `sw.py status` shows progress.
5. **Open it up.** `sw.py access --root R --home --tailscale-port 8446` prints what it would change; show the user, then add `--run`. Windows asks for permission on the PC's own screen, so say that before you run it. If the prompt is declined or times out, stop and tell the user; do not raise it again unasked.
   - `--home`: a firewall rule for this program only, private networks only, local devices only.
   - `--tailscale-port N`: an HTTPS address only the user's own Tailscale devices can open. It refuses a port that is already in use.
   - `--tailnet-direct`, used alone: no admin rights and no prompt. The server listens only on the PC's Tailscale address (`http://`, inside Tailscale's encryption). Use it when nobody is at the PC to click Yes, or home speakers do not matter. It turns off home network access.
   - Give the user only addresses that `status` reports as answering. One that waits on a prompt does not work yet.
   - Never use `tailscale funnel` or router port forwarding; both put the server on the public internet.
6. **Check.** `sw.py status --root R` must say "answers" for each address before you tell the user it works.

## On the phone

The web player works in any browser at the addresses `status` prints: albums, playlists, and shuffle. Firefox on Android stops after a song or two once the screen locks. For background play and offline copies use an app; read [references/phone-apps.md](references/phone-apps.md) before you recommend one or explain casting.

## Old playlists

`sw.py playlist-import --root R FILE.m3u ... --show-missing` matches by artist, title and length, so dead paths do not matter. It changes nothing until `--apply`. Wait for the scan to finish first, or tracks will be reported missing. It reads M3U and M3U8 only.

## Upkeep and trouble

| Need | Do |
|---|---|
| Server down | `sw.py start --root R`, then the end of `R/data/navidrome.log` |
| New version | Read its release notes, then `sw.py install --root R --upgrade` (copies the database first) |
| "login refused" | The user changed the password in the player: update `R/login.txt` |
| HTTP 429 | Navidrome allows 5 logins per 20 seconds. Wait |
| Tracks vanish from the player | The drive is off. They come back at the next scan |
| Phone works at home, not away | Tailscale is off on the phone, or `--tailscale-port` was never applied |
| One song plays, then silence until the phone is unlocked | Firefox on Android (bug 1894494). Use Chrome or an app; no server setting changes it |
| Tapping a song plays only that one | The Songs list queues one song. Start from an album or playlist, or use Shuffle All |
| The user cannot open `login.txt` from where they are | Ask which device and which channel they want; Tailscale device names do not say whose phone it is. A share page plays with no login meanwhile ([phone-apps.md](references/phone-apps.md)) |
| PC asleep | Nothing streams. Ask before changing sleep settings |

Research and sources: `RESEARCH.md` at the repo root. Lessons: `LEARNINGS.md`.
