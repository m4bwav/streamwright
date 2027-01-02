# Phone apps and casting

Checked 2026-12-28 on each project's own pages. Any Subsonic-compatible app works with Navidrome; the full list is at https://www.navidrome.org/apps/.

| App | Cost | Casting | Get it |
|---|---|---|---|
| Tempus (Android) | free, GPL-3.0 | Chromecast, only in the GitHub build; its README calls it "rudimentary" | https://github.com/eddyizm/tempus/releases, the `app-tempus` file |
| Symfonium (Android) | free trial, then one payment | Chromecast, Sonos, UPnP/DLNA, Kodi | https://play.google.com/store/apps/details?id=app.symfonik.music.player |

The F-Droid and IzzyOnDroid builds of Tempus (`app-degoogled`) have no Chromecast.

## The web player on a phone

Checked 2026-12-31. In Firefox for Android the next song may not start while the device is locked; it starts when the screen is unlocked. Mozilla reproduced it on a Pixel and a Galaxy S24 and the bug is open: https://bugzilla.mozilla.org/show_bug.cgi?id=1894494. The reporter does not see it in Chrome or Firefox Focus. In `navidrome.log` it shows as "Streaming file" lines whose gaps are longer than the songs.

## Installing Tempus

Checked 2027-01-02 against Tempus 4.35.0 and its `USAGE.md`. The repository is public, so the download needs no GitHub account. On the phone, open `https://github.com/eddyizm/tempus/releases/latest` in Chrome and download `app-tempus-release.apk`, then open the file and allow Chrome to install apps when Android asks.

In Tempus, tap "Open server editor" and fill in:

- Server name: any name.
- User name and Password: the server login.
- Public URL: the Tailscale address.
- Plaintext password: leave it off. Navidrome accepts token login.
- Set a local URL: turn it on and enter the home network address.

Tap Create, then "Go to login", then the server in the list.

## A phone that does not have the login yet

Checked 2027-01-02 on Navidrome 0.66.0. Every share has a player page at `<server address>/share/<id>`, and it opens in a browser with no login. A phone on the tailnet can play a shared playlist there before its owner has the password. The id is the `sid` field inside the token of the share's stream links.

To get the login itself to a phone, ask the user which device and which channel. `tailscale file cp` reaches only devices on the owner's own account. In one run it hung with no error although the phone answered a ping, so give it a time limit.

## Two addresses

Both apps take a home and an away address. In Tempus, put the home network address in **Local URL** and the Tailscale address in the main (public) URL. It uses the local one when it answers.

## Casting to speakers

Navidrome does not cast by itself; the phone app does it. The speaker then fetches the music **from the server directly**, not through the phone. So:

- The app must be using the home network address. A speaker cannot join Tailscale, so the Tailscale address plays on the phone and stays silent on the speaker.
- The home firewall rule (`sw.py access --home`) must be in place.
- Speakers on a guest network cannot reach the PC.

Bluetooth from the phone needs none of this.
