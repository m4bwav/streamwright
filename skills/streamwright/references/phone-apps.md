# Phone apps and casting

Checked 2026-12-28 on each project's own pages. Any Subsonic-compatible app works with Navidrome; the full list is at https://www.navidrome.org/apps/.

| App | Cost | Casting | Get it |
|---|---|---|---|
| Tempus (Android) | free, GPL-3.0 | Chromecast, only in the GitHub build; its README calls it "rudimentary" | https://github.com/eddyizm/tempus/releases, the `app-tempus` file |
| Symfonium (Android) | free trial, then one payment | Chromecast, Sonos, UPnP/DLNA, Kodi | https://play.google.com/store/apps/details?id=app.symfonik.music.player |

The F-Droid and IzzyOnDroid builds of Tempus (`app-degoogled`) have no Chromecast.

## The web player on a phone

Checked 2026-12-31. In Firefox for Android the next song may not start while the device is locked; it starts when the screen is unlocked. Mozilla reproduced it on a Pixel and a Galaxy S24 and the bug is open: https://bugzilla.mozilla.org/show_bug.cgi?id=1894494. The reporter does not see it in Chrome or Firefox Focus. In `navidrome.log` it shows as "Streaming file" lines whose gaps are longer than the songs.

## Two addresses

Both apps take a home and an away address. In Tempus, put the home network address in **Local URL** and the Tailscale address in the main (public) URL. It uses the local one when it answers.

## Casting to speakers

Navidrome does not cast by itself; the phone app does it. The speaker then fetches the music **from the server directly**, not through the phone. So:

- The app must be using the home network address. A speaker cannot join Tailscale, so the Tailscale address plays on the phone and stays silent on the speaker.
- The home firewall rule (`sw.py access --home`) must be in place.
- Speakers on a guest network cannot reach the PC.

Bluetooth from the phone needs none of this.
