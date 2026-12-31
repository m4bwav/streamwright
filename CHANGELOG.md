# Changelog

## 0.1.4 - 2026-12-31
- Phone advice: Firefox for Android can stop between songs while the device is locked (Mozilla bug 1894494), and how to recognise it in the server log. Use Chrome or an app.
- Trouble table: the web player's Songs list queues only the tapped song (Navidrome 0.66.0, `ui/src/song/SongList.jsx`).

## 0.1.3 - 2026-12-28
- access `--tailscale-port`: refuses a port that another program already uses on the Tailscale address. `tailscale serve` accepts it without a warning and the address then fails with a TLS error.

## 0.1.2 - 2026-12-28
- access `--tailnet-direct`: opens the server to the owner's Tailscale devices without admin rights, by listening only on the PC's Tailscale address.
- `status`, `library` and `playlist-import` follow the address in the config.

## 0.1.1 - 2026-12-28
- setup: turns off Navidrome's automatic playlist import, which made one playlist per album `.m3u` file. Use `playlist-import` for the ones you want.

## 0.1.0 - 2026-12-28
- sw.py: survey, install (checksum verified, `--upgrade` copies the database first), setup, library, access, status, start, stop, playlist-import.
- Skill, and a reference on phone apps and casting.
