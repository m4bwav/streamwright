#!/usr/bin/env python3
"""streamwright: run a private Navidrome music server on a Windows PC.

Stdlib only, Python 3.11+. Never writes to, moves or deletes music files.
Everything it creates lives under one folder (--root), except the logon task
and, after a Windows admin prompt, one firewall rule and one Tailscale address.
"""
import argparse
import difflib
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
import tomllib
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

AUDIO = {".mp3", ".flac", ".m4a", ".ogg", ".opus", ".wma", ".wav", ".aac", ".ape", ".aiff", ".wv"}
REPO = "https://api.github.com/repos/navidrome/navidrome/releases"
AGENT = {"User-Agent": "streamwright"}
NO_WINDOW = 0x08000000


def die(msg):
    sys.exit(f"error: {msg}")


def http(url, data=None, headers=None, timeout=30):
    req = urllib.request.Request(url, data=data, headers={**AGENT, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def powershell(script, check=True):
    """Run a script with PowerShell. Values go in through ps_quote, never raw."""
    p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                       capture_output=True, text=True, errors="replace", creationflags=NO_WINDOW)
    if check and p.returncode:
        die((p.stderr or p.stdout).strip() or f"PowerShell exit {p.returncode}")
    return p.stdout.strip()


def ps_quote(value):
    return "'" + str(value).replace("'", "''") + "'"


# ---------- server folder ----------

class Server:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.exe = self.root / "app" / "navidrome.exe"
        self.toml = self.root / "navidrome.toml"
        self.login = self.root / "login.txt"
        self.data = self.root / "data"
        self.token = ""

    def config(self):
        if not self.toml.is_file():
            die(f"no navidrome.toml in {self.root}; run setup first")
        return tomllib.loads(self.toml.read_text(encoding="utf-8-sig"))

    @property
    def port(self):
        return int(self.config().get("Port", 4533))

    @property
    def base(self):
        address = self.config().get("Address", "0.0.0.0")
        return f"http://{'127.0.0.1' if address in ('0.0.0.0', '127.0.0.1') else address}:{self.port}"

    def set_address(self, address):
        """Change where the server listens, and restart it if that is a change."""
        if self.config().get("Address") == address:
            return
        self.toml.write_text(with_address(self.toml.read_text(encoding="utf-8-sig"), address), encoding="utf-8")
        stop(self)
        start(self)

    @property
    def task(self):
        return "Navidrome music server" + ("" if self.port == 4533 else f" ({self.port})")

    def credentials(self):
        if not self.login.is_file():
            die(f"no {self.login}; put 'username: NAME' and 'password: SECRET' lines in it")
        found = dict(re.findall(r"^(username|password):\s*(.+?)\s*$",
                                self.login.read_text(encoding="utf-8-sig"), re.M))
        if len(found) != 2:
            die(f"{self.login} needs a username: and a password: line")
        return found["username"], found["password"]

    def ping(self):
        try:
            http(self.base + "/ping", timeout=3)
            return True
        except OSError:
            return False

    def wait(self, seconds=40):
        end = time.time() + seconds
        while time.time() < end:
            if self.ping():
                return True
            time.sleep(1)
        return False

    def native(self, path, body=None):
        """Navidrome's own API, used for libraries."""
        user, pw = self.credentials()
        head = {"Content-Type": "application/json"}
        try:
            if not self.token:
                self.token = self.sign_in(user, pw, head)
            head["X-ND-Authorization"] = "Bearer " + self.token
            return json.loads(http(self.base + path,
                                   json.dumps(body).encode() if body is not None else None, head))
        except urllib.error.HTTPError as e:
            if e.code == 401:
                die(f"login refused; if you changed the password in the player, update {self.login}")
            die(f"{path}: HTTP {e.code} {e.read().decode(errors='replace')[:300]}")

    def sign_in(self, user, pw, head):
        """Navidrome allows 5 logins per 20 seconds, so wait once when it says 429."""
        body = json.dumps({"username": user, "password": pw}).encode()
        try:
            return json.loads(http(self.base + "/auth/login", body, head))["token"]
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
        time.sleep(21)
        return json.loads(http(self.base + "/auth/login", body, head))["token"]

    def subsonic(self, call, params=()):
        """Subsonic API, used for scan state, search and playlists. Token login, POST body."""
        user, pw = self.credentials()
        salt = secrets.token_hex(8)
        fields = [("u", user), ("t", hashlib.md5((pw + salt).encode()).hexdigest()), ("s", salt),
                  ("v", "1.16.1"), ("c", "streamwright"), ("f", "json"), *params]
        out = json.loads(http(f"{self.base}/rest/{call}.view",
                              urllib.parse.urlencode(fields).encode()))["subsonic-response"]
        if out["status"] != "ok":
            die(f"{call}: {out.get('error', {}).get('message', 'failed')} (login file: {self.login})")
        return out


# ---------- pure helpers (tested offline) ----------

def survey_tree(folder):
    """Audio count and bytes for each direct subfolder, plus '.' for loose files."""
    rows = {}
    folder = Path(folder)
    for base, _, files in os.walk(folder):
        rel = Path(base).relative_to(folder)
        key = rel.parts[0] if rel.parts else "."
        for name in files:
            if Path(name).suffix.lower() in AUDIO:
                n, size = rows.get(key, (0, 0))
                try:
                    size += os.path.getsize(os.path.join(base, name))
                except OSError:
                    pass
                rows[key] = (n + 1, size)
    return rows


def make_config(music, root, port, ffmpeg=""):
    q = lambda v: json.dumps(str(v), ensure_ascii=False)  # valid TOML basic string
    lines = ["# Written by streamwright. Options: https://www.navidrome.org/docs/usage/configuration/options/",
             f"MusicFolder = {q(music)}", f"DataFolder = {q(Path(root) / 'data')}",
             f"CacheFolder = {q(Path(root) / 'data' / 'cache')}",
             f"LogFile = {q(Path(root) / 'data' / 'navidrome.log')}",
             "# 127.0.0.1 = this PC only. The access command changes it for the home network.",
             "Address = '127.0.0.1'", f"Port = {int(port)}",
             "TranscodingCacheSize = '5GB'", "ImageCacheSize = '1GB'", "EnableInsightsCollector = false",
             "# Album folders are full of .m3u files; importing them buries the real playlists.",
             "AutoImportPlaylists = false"]
    if ffmpeg:
        lines.append(f"FFmpegPath = {q(ffmpeg)}")
    return "\n".join(lines + ["", "[Scanner]", "Schedule = '@every 24h'", ""])


def with_address(toml_text, address):
    new, count = re.subn(r"(?m)^Address\s*=.*$", f"Address = '{address}'", toml_text)
    if count != 1:
        raise ValueError("navidrome.toml needs exactly one Address line")
    return new


def checksum_for(text, name):
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == name:
            return parts[0].lower()
    return None


def read_text(path):
    raw = Path(path).read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def parse_m3u(text):
    """List of {artist, title, seconds} from an M3U; falls back to the file name."""
    out, info = [], None
    for line in map(str.strip, text.splitlines()):
        if line.upper().startswith("#EXTINF:"):
            secs, _, label = line[8:].partition(",")
            m = re.match(r"-?\d+", secs)
            info = (int(m.group()) if m else 0, label.strip())
        elif line and not line.startswith("#"):
            stem = re.split(r"[\\/]", line)[-1].rsplit(".", 1)[0]
            secs, label = info or (0, stem)
            artist, sep, title = (label or stem).partition(" - ")
            if not sep:
                artist, title = "", label or stem
            out.append({"artist": artist.strip(), "title": title.strip(), "seconds": max(secs, 0)})
            info = None
    return out


def norm(text):
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[\(\[].*?[\)\]]", " ", text).replace("&", " and ")
    text = re.sub(r"[^a-z0-9 ]", "", text)
    return " ".join(w for w in text.split() if w != "the")


def score(want, song):
    """0 to 1. Title and artist must both agree; length only breaks ties."""
    a, b = norm(want["title"]), norm(song.get("title"))
    if not a or not b:
        return 0.0
    title = difflib.SequenceMatcher(None, a, b).ratio()
    if title < 0.88:
        return 0.0
    if want["artist"]:
        x, y = norm(want["artist"]), norm(song.get("artist"))
        artist = 1.0 if x and x == y else difflib.SequenceMatcher(None, x, y).ratio()
        if artist < 0.8:
            return 0.0
    else:
        artist = 0.5
    near = 0.0
    if want["seconds"] and song.get("duration"):
        near = max(0.0, 1 - abs(want["seconds"] - song["duration"]) / 30)
    return round(0.45 * title + 0.4 * artist + 0.15 * near, 3)


# ---------- commands ----------

def cmd_survey(a):
    for folder in a.folders:
        if not Path(folder).is_dir():
            print(f"{folder}: not found")
            continue
        rows = survey_tree(folder)
        print(f"{folder}: {sum(n for n, _ in rows.values())} tracks")
        for name, (n, size) in sorted(rows.items(), key=lambda r: -r[1][0])[:a.top]:
            print(f"  {n:7d}  {size / 1e9:7.1f} GB  {name}")


def fetch_release(srv, version):
    url = f"{REPO}/tags/{version}" if version else f"{REPO}/latest"
    rel = json.loads(http(url))
    assets = {x["name"]: x["browser_download_url"] for x in rel["assets"]}
    name = next((n for n in assets if n.endswith("_windows_amd64.zip")), None)
    if not name or "navidrome_checksums.txt" not in assets:
        die(f"release {rel['tag_name']} has no Windows zip or checksum list")
    want = checksum_for(http(assets["navidrome_checksums.txt"]).decode(), name)
    folder = srv.root / "download"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / name
    target.write_bytes(http(assets[name], timeout=300))
    got = hashlib.sha256(target.read_bytes()).hexdigest()
    if got != want:
        target.unlink()
        die(f"checksum mismatch for {name}: published {want}, got {got}")
    print(f"downloaded {rel['tag_name']}, checksum OK")
    return target


def cmd_install(a):
    srv = Server(a.root)
    if srv.exe.exists() and not a.upgrade:
        die(f"{srv.exe} exists; use --upgrade to replace it")
    package = fetch_release(srv, a.version)
    running = False
    if srv.exe.exists():
        running = srv.toml.is_file() and srv.ping()
        stop(srv)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        for db in srv.data.glob("navidrome.db*"):
            keep = srv.root / "backup" / stamp
            keep.mkdir(parents=True, exist_ok=True)
            shutil.copy2(db, keep / db.name)
            print(f"database copied to {keep / db.name}")
    with zipfile.ZipFile(package) as z:
        srv.exe.parent.mkdir(parents=True, exist_ok=True)
        srv.exe.write_bytes(z.read("navidrome.exe"))
    print(subprocess.run([srv.exe, "--version"], capture_output=True, text=True).stdout.strip())
    if running:
        start(srv)


def start(srv):
    if srv.ping():
        print("already running")
        return
    found = powershell(f"if (Get-ScheduledTask -TaskName {ps_quote(srv.task)} -ErrorAction SilentlyContinue) {{ 'yes' }}")
    if found == "yes":
        powershell(f"Start-ScheduledTask -TaskName {ps_quote(srv.task)}")
    else:
        subprocess.Popen([srv.exe, "-c", srv.toml], cwd=srv.root, creationflags=NO_WINDOW,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not srv.wait():
        die(f"server did not answer; read {srv.data / 'navidrome.log'}")
    print(f"running at {srv.base}")


def stop(srv):
    """Stops only processes started from this folder's navidrome.exe."""
    powershell("Get-CimInstance Win32_Process -Filter \"Name='navidrome.exe'\" | "
               f"Where-Object ExecutablePath -eq {ps_quote(srv.exe)} | "
               "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }")
    time.sleep(2)


def cmd_setup(a):
    srv = Server(a.root)
    if not srv.exe.is_file():
        die("run install first")
    if srv.toml.exists():
        die(f"{srv.toml} exists; this folder is already set up")
    music = Path(a.music).resolve()
    if not music.is_dir():
        die(f"{music} is not a folder")
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", a.port)) == 0:
            die(f"port {a.port} is in use; pick another with --port")
    srv.data.mkdir(parents=True, exist_ok=True)
    srv.toml.write_text(make_config(music, srv.root, a.port, shutil.which("ffmpeg") or ""), encoding="utf-8")
    if not a.no_autostart:
        conhost = Path(os.environ["WINDIR"]) / "System32" / "conhost.exe"
        args = f'--headless "{srv.exe}" -c "{srv.toml}"'
        powershell(
            "$ErrorActionPreference='Stop';"
            f"$a=New-ScheduledTaskAction -Execute {ps_quote(conhost)} -Argument {ps_quote(args)} -WorkingDirectory {ps_quote(srv.root)};"
            "$t=New-ScheduledTaskTrigger -AtLogOn -User \"$env:USERDOMAIN\\$env:USERNAME\";"
            "$s=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries"
            " -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1);"
            f"Register-ScheduledTask -TaskName {ps_quote(srv.task)} -Action $a -Trigger $t -Settings $s | Out-Null")
        print("starts by itself when you log in")
    start(srv)
    # Claim the admin account before anything beyond this PC can reach the server.
    pw = secrets.token_hex(10)
    srv.login.write_text(f"Navidrome login\nusername: {a.user}\npassword: {pw}\n", encoding="utf-8")
    subprocess.run(["icacls", srv.login, "/inheritance:r", "/grant:r", f"{os.environ['USERNAME']}:F"],
                   capture_output=True, check=True)
    http(srv.base + "/auth/createAdmin", json.dumps({"username": a.user, "password": pw}).encode(),
         {"Content-Type": "application/json"})
    print(f"admin account '{a.user}' created; the password is in {srv.login}")


def cmd_library(a):
    srv = Server(a.root)
    have = srv.native("/api/library")
    if a.add:
        name, path = a.add[0], Path(a.add[1]).resolve()
        if not path.is_dir():
            die(f"{path} is not a folder")
        for lib in have:
            other = Path(lib["path"])
            if path == other or path in other.parents or other in path.parents:
                die(f"{path} overlaps library '{lib['name']}' ({other})")
        srv.native("/api/library", {"name": name, "path": str(path)})
        print(f"added {name}; the scan starts by itself")
        have = srv.native("/api/library")
    for lib in have:
        print(f"{lib['id']:>3}  {lib.get('totalSongs', 0):7d} songs  {lib.get('totalAlbums', 0):6d} albums  {lib['name']}  {lib['path']}")


def lan_address():
    """The address other devices at home use: the adapter that has the default gateway."""
    out = powershell("(Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq 'Up' } |"
                     " Select-Object -First 1).IPv4Address.IPAddress", check=False)
    return out.splitlines()[0] if out else ""


def tailscale_exe():
    found = shutil.which("tailscale") or r"C:\Program Files\Tailscale\tailscale.exe"
    return found if Path(found).is_file() else ""


def port_taken(address, port):
    """True when a program already listens on this address, or on all addresses."""
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, getattr(socket, "SO_EXCLUSIVEADDRUSE", socket.SO_REUSEADDR), 1)
        try:
            s.bind((address, port))
        except OSError:
            return True
    return False


def cmd_status(a):
    srv = Server(a.root)
    if not srv.ping():
        print("server: not running (sw.py start)")
        return 1
    scan = srv.subsonic("getScanStatus")["scanStatus"]
    print(f"server: running, {scan.get('count', 0)} tracks" + (", scan in progress" if scan.get("scanning") else ""))
    address = srv.config().get("Address", "0.0.0.0")
    direct = address not in ("0.0.0.0", "127.0.0.1")
    checks = [("Tailscale devices, and this PC" if direct else "this PC", srv.base)]
    if address == "0.0.0.0" and lan_address():
        checks.append(("home network", f"http://{lan_address()}:{srv.port}"))
    if tailscale_exe():
        out = subprocess.run([tailscale_exe(), "serve", "status", "--json"], capture_output=True, text=True).stdout
        try:
            web = json.loads(out or "{}").get("Web") or {}
        except ValueError:
            web = {}
        for host, site in web.items():
            if any(h.get("Proxy", "").endswith(f":{srv.port}") for h in site.get("Handlers", {}).values()):
                checks.append(("away (Tailscale)", f"https://{host}"))
    for label, url in checks:
        try:
            http(url + "/ping", timeout=15)
            state = "answers"
        except OSError as e:
            state = f"NO ANSWER ({e})"
        print(f"{label}: {url}  {state}")


def cmd_access(a):
    """One admin prompt for the firewall rule and, if asked, the Tailscale address."""
    srv = Server(a.root)
    srv.native("/api/library")  # signs in, so a server with no admin account is never opened
    if a.tailnet_direct:
        if a.home or a.tailscale_port:
            die("--tailnet-direct is the no-admin alternative; use it alone")
        found = subprocess.run([tailscale_exe(), "ip", "-4"], capture_output=True, text=True).stdout.split() if tailscale_exe() else []
        if not found:
            die("Tailscale is not installed or not connected")
        print(f"The server will listen only on {found[0]}, which only your own Tailscale devices can reach.")
        if a.run:
            srv.set_address(found[0])
        else:
            print("Nothing changed. Add --run to apply it. No admin rights needed.")
        return
    log = srv.root / "access.log"
    steps = []
    if a.home:
        rule = f"Navidrome {srv.port} (home network)"
        steps.append(f"if (-not (Get-NetFirewallRule -DisplayName {ps_quote(rule)} -ErrorAction SilentlyContinue)) {{ "
                     f"New-NetFirewallRule -DisplayName {ps_quote(rule)} -Direction Inbound -Action Allow -Protocol TCP "
                     f"-LocalPort {srv.port} -Program {ps_quote(srv.exe)} -Profile Private -RemoteAddress LocalSubnet | Out-Null }}; 'firewall ok'")
    if a.tailscale_port:
        if not tailscale_exe():
            die("Tailscale is not installed")
        found = subprocess.run([tailscale_exe(), "ip", "-4"], capture_output=True, text=True).stdout.split()
        if not found:
            die("Tailscale is not connected")
        if port_taken(found[0], a.tailscale_port):
            die(f"port {a.tailscale_port} is already in use on {found[0]}; pick another")
        steps.append(f"& {ps_quote(tailscale_exe())} serve --bg --https={a.tailscale_port} http://127.0.0.1:{srv.port}; \"tailscale exit $LASTEXITCODE\"")
    if not steps:
        die("choose --home, --tailscale-port N, both, or --tailnet-direct")
    script = "$ErrorActionPreference='Stop'\n& {\n  try {\n    " + "\n    ".join(steps) + \
             "\n  } catch { \"FAILED: $_\" }\n} *>&1 | Out-String | Set-Content -Encoding utf8 " + ps_quote(log) + "\n"
    print(script)
    if not a.run:
        print("Nothing changed. Add --run to ask Windows for permission and apply it.")
        return
    path = srv.root / "access.ps1"
    path.write_text(script, encoding="utf-8-sig")
    log.unlink(missing_ok=True)
    print("Waiting for Yes on the Windows permission prompt on the PC...", flush=True)
    args = f'-NoProfile -ExecutionPolicy Bypass -File "{path}"'
    powershell("try { Start-Process powershell -Verb RunAs -WindowStyle Hidden -Wait -ErrorAction Stop"
               f" -ArgumentList {ps_quote(args)} }} catch {{ [Console]::Error.WriteLine('permission prompt declined or timed out; nothing changed'); exit 1 }}")
    result = log.read_text(encoding="utf-8-sig") if log.exists() else "FAILED: no log written"
    print(result)
    if "FAILED" in result or re.search(r"tailscale exit [^0]", result):
        die("access step failed")
    if a.home:
        srv.set_address("0.0.0.0")
    elif srv.config().get("Address") != "0.0.0.0":
        srv.set_address("127.0.0.1")  # tailscale serve forwards to this address


def cmd_playlist_import(a):
    srv = Server(a.root)
    taken = {p["name"] for p in srv.subsonic("getPlaylists")["playlists"].get("playlist", [])}
    for file in a.files:
        wanted, found, missing = parse_m3u(read_text(file)), [], []
        for w in wanted:
            songs = []
            for query in (f"{norm(w['artist'])} {norm(w['title'])}".strip(), norm(w["title"])):
                if query and not songs:
                    hits = srv.subsonic("search3", [("query", query), ("songCount", 40), ("albumCount", 0), ("artistCount", 0)])
                    songs = [s for s in hits.get("searchResult3", {}).get("song", []) if score(w, s)]
            if songs:
                found.append(max(songs, key=lambda s: score(w, s))["id"])
            else:
                missing.append(f"{w['artist']} - {w['title']}")
        name = Path(file).stem
        print(f"{name}: {len(found)} of {len(wanted)} tracks matched")
        for m in missing if a.show_missing else []:
            print(f"    missing: {m}")
        if not a.apply or not found:
            continue
        if name in taken:
            print(f"    skipped: a playlist called '{name}' already exists")
            continue
        srv.subsonic("createPlaylist", [("name", name), *(("songId", i) for i in found)])
        print(f"    playlist '{name}' created")
    if not a.apply:
        print("Nothing changed. Add --apply to create the playlists.")


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, text, root=True):
        c = sub.add_parser(name, help=text, description=text)
        if root:
            c.add_argument("--root", required=True, help="folder that holds the server")
        c.set_defaults(fn=fn)
        return c

    c = add("survey", cmd_survey, "count tracks per subfolder (read-only)", root=False)
    c.add_argument("folders", nargs="+")
    c.add_argument("--top", type=int, default=20)
    c = add("install", cmd_install, "download Navidrome and check its SHA-256")
    c.add_argument("--version", help="release tag, for example v0.66.0 (default: latest)")
    c.add_argument("--upgrade", action="store_true", help="replace the program; the database is copied first")
    c = add("setup", cmd_setup, "write the config, start the server, create the admin account")
    c.add_argument("--music", required=True, help="first music folder")
    c.add_argument("--user", default="admin")
    c.add_argument("--port", type=int, default=4533)
    c.add_argument("--no-autostart", action="store_true")
    c = add("library", cmd_library, "list libraries or add one")
    c.add_argument("--add", nargs=2, metavar=("NAME", "FOLDER"))
    c = add("access", cmd_access, "open the server to the home network and Tailscale (prints the script unless --run)")
    c.add_argument("--home", action="store_true", help="devices on the home network")
    c.add_argument("--tailscale-port", type=int, help="HTTPS port on your tailnet, for example 8446")
    c.add_argument("--tailnet-direct", action="store_true", help="Tailscale devices only, without admin rights (plain http inside Tailscale's encryption)")
    c.add_argument("--run", action="store_true")
    add("status", cmd_status, "is it running, how many tracks, which addresses answer")
    add("start", lambda a: start(Server(a.root)), "start the server")
    add("stop", lambda a: stop(Server(a.root)), "stop the server")
    c = add("playlist-import", cmd_playlist_import, "rebuild M3U playlists by artist and title, even if their paths are dead")
    c.add_argument("files", nargs="+")
    c.add_argument("--apply", action="store_true")
    c.add_argument("--show-missing", action="store_true")
    a = p.parse_args(argv)
    if sys.platform != "win32" and a.cmd != "survey":
        die("only Windows is supported")
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
