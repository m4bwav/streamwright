<p align="center"><img src=".github/images/logo.png" width="160" alt=""></p>

# streamwright

Play your own music collection on your phone, at home or away, straight from your Windows PC. No cloud, no subscription, and your files stay where they are.

streamwright is an agent plugin. Ask your agent to "stream my music to my phone" and it finds your music folders, installs [Navidrome](https://www.navidrome.org/) (a free, open source music server), and gives you an address to open. From there you can shuffle everything, pick an album or make playlists.

Works with any agent that loads skills: Claude Code, Copilot, Codex, Cursor, Gemini CLI.

## What it takes care of

- **Keeps music separate.** It counts what is in each folder first, so podcasts and lectures stay out of your shuffle.
- **Checks the download** against the SHA-256 that Navidrome publishes.
- **Claims the admin account first**, before any other device can reach the server.
- **Opens only what you ask for.** Home network access is one firewall rule for local devices. Away from home, it uses [Tailscale](https://tailscale.com/), so the server is never on the public internet. Both need one Windows permission prompt, and you see the exact script beforehand. For Tailscale alone, `access --tailnet-direct` needs no prompt.
- **Rebuilds old playlists.** M3U files from a long-gone folder are matched again by artist, title and length.
- **Never changes your music files.**

## Install

Claude Code:

```
/plugin marketplace add m4bwav/streamwright
/plugin install streamwright@streamwright
```

Google Antigravity: `agy plugin install https://github.com/m4bwav/streamwright`.

Other agents: copy `skills/streamwright` into the agent's skills folder.

## Use it without an agent

One script, Python 3.11 or later, no packages:

```
python sw.py survey "D:\Music"
python sw.py install --root D:\navidrome
python sw.py setup --root D:\navidrome --music "D:\Music" --user me
python sw.py library --root D:\navidrome --add "Soundtracks" "E:\Soundtracks"
python sw.py access --root D:\navidrome --home --tailscale-port 8446 --run
python sw.py status --root D:\navidrome
python sw.py playlist-import --root D:\navidrome old-mix.m3u --apply
```

`access` and `playlist-import` only show what they would do until you add `--run` or `--apply`.

## Good to know

- Windows only for now.
- The PC has to be on and awake to play music.
- Navidrome does not cast to speakers itself; a phone app does. See [phone apps and casting](skills/streamwright/references/phone-apps.md).
- To remove it: `sw.py stop`, delete the "Navidrome music server" task in Task Scheduler and the "Navidrome" firewall rule, run `tailscale serve --https=8446 off`, then delete the server folder.

MIT licensed. Navidrome is a separate project under GPL-3.0; streamwright downloads it from its own releases and does not include it.
