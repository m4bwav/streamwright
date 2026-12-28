# Research

Checked 2026-12-28 against Navidrome 0.66.0. Next check due 2027-01-28: Deezer may close its public API in January 2027, which affects artist images.

| Finding | Design response |
|---|---|
| The Windows MSI installs a service and needs admin rights. The portable zip does not. | Portable build plus a logon task. |
| The first person to open a new server creates its admin account; no config option does it. | `setup` listens on 127.0.0.1 and claims the account at once. |
| Several libraries are supported since 0.58; they are added in the web UI or its API, not in the config file. | `library --add` uses the API. |
| Release 0.66.0 fixes nine security reports and says to back up the database before upgrading. | `install --upgrade` stops the server and copies the database first. |
| Navidrome has no Chromecast, DLNA or UPnP output. Jukebox mode plays on the server's own sound card through mpv. | Casting is left to the phone app. |
| When a phone app casts, the speaker fetches from the server itself. | Home network access is separate from Tailscale access. |
| `AutoImportPlaylists` is on by default and imports every `.m3u` in the library. | Off; `playlist-import` adds chosen files. |
| Usage reporting is on by default. | `EnableInsightsCollector = false`. |

Not tested yet: casting to a real speaker, and the `access --run` step from end to end.

## Sources

- https://www.navidrome.org/docs/installation/windows/
- https://www.navidrome.org/docs/usage/configuration/options/
- https://www.navidrome.org/docs/usage/features/multi-library/
- https://www.navidrome.org/docs/usage/features/jukebox/
- https://github.com/navidrome/navidrome/releases/tag/v0.66.0
- https://github.com/eddyizm/tempus (README and USAGE.md)
- https://www.symfonium.app/
