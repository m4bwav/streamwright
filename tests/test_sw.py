"""Offline tests: python tests/test_sw.py (prints ok)."""
import sys
import tempfile
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "streamwright" / "scripts"))
import sw  # noqa: E402


def test_survey():
    with tempfile.TemporaryDirectory() as d:
        for rel in ("A/x/1.mp3", "A/2.FLAC", "B/cover.jpg", "loose.ogg"):
            f = Path(d, rel)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b"12345")
        assert sw.survey_tree(d) == {"A": (2, 10), ".": (1, 5)}


def test_config_survives_odd_paths():
    cfg = tomllib.loads(sw.make_config(r"D:\Bob's Müsic", r"F:\nd", 4600, r"C:\ff\ffmpeg.exe"))
    assert cfg["MusicFolder"] == r"D:\Bob's Müsic"
    assert cfg["Port"] == 4600 and cfg["Address"] == "127.0.0.1"
    assert cfg["EnableInsightsCollector"] is False
    assert cfg["AutoImportPlaylists"] is False
    assert cfg["Scanner"]["Schedule"] == "@every 24h"


def test_access_edit_matches_config():
    cfg = tomllib.loads(sw.with_address(sw.make_config("m", "r", 1), "100.64.0.9"))
    assert cfg["Address"] == "100.64.0.9" and cfg["Port"] == 1
    try:
        sw.with_address("Port = 1", "0.0.0.0")
    except ValueError:
        return
    raise AssertionError("a config without an Address line must be refused")


def test_checksum():
    text = "aa11  other.zip\nBB22 *navidrome_1_windows_amd64.zip\n"
    assert sw.checksum_for(text, "navidrome_1_windows_amd64.zip") == "bb22"
    assert sw.checksum_for(text, "missing.zip") is None


def test_m3u():
    text = "#EXTM3U\n#EXTINF:190,Beatles - Ticket To Ride\n\\MP3s\\Beatles\\x.mp3\n\\MP3s\\Beatles - I Am the Walrus.mp3\n/a/b/Untitled.mp3\n"
    got = sw.parse_m3u(text)
    assert got[0] == {"artist": "Beatles", "title": "Ticket To Ride", "seconds": 190}
    assert got[1] == {"artist": "Beatles", "title": "I Am the Walrus", "seconds": 0}
    assert got[2] == {"artist": "", "title": "Untitled", "seconds": 0}


def test_m3u_old_encoding():
    with tempfile.TemporaryDirectory() as d:
        f = Path(d, "a.m3u")
        f.write_bytes("Beyoncé - Halo.mp3".encode("cp1252"))
        assert sw.parse_m3u(sw.read_text(f))[0]["artist"] == "Beyoncé"


def test_score():
    want = {"artist": "Beatles", "title": "Ticket To Ride", "seconds": 190}
    right = {"artist": "The Beatles", "title": "Ticket to Ride (Remastered)", "duration": 191}
    assert sw.score(want, right) > 0.9
    assert sw.score(want, {**right, "artist": "The Carpenters"}) == 0
    assert sw.score(want, {**right, "title": "Yesterday"}) == 0
    assert sw.score(want, right) > sw.score(want, {**right, "duration": 400})


def test_port_taken():
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        port = s.getsockname()[1]
        assert sw.port_taken("127.0.0.1", port)
    assert not sw.port_taken("127.0.0.1", port)


def test_ps_quote():
    assert sw.ps_quote("it's; rm") == "'it''s; rm'"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
