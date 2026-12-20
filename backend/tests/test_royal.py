"""Royal desktop entry and offline asset checks."""
from pathlib import Path
import json
import re
from xml.etree import ElementTree

import pytest
import launch

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"


@pytest.mark.parametrize("page,scope,key,expected", [
    ("index.html", "process", "new", True),
    ("index.html", "configured", "existing", True),
    ("index.html", "configured", "different", False),
    ("benchmark.html", "process", "new", False),
])
def test_repeat_launch_requires_matching_build_and_configured_key(monkeypatch, page, scope, key, expected):
    class LocalServer:
        status = 200

        def request(self, method, path):
            assert method == "GET"
            self.path = path

        def getresponse(self):
            return self

        def read(self, size):
            return {
                "/health": b'{"status":"healthy"}',
                "/": (FRONTEND / page).read_bytes(),
                "/api/query/evidence/key": json.dumps({
                    "algorithm": "Ed25519", "public_key": "existing"
                }).encode(),
            }[self.path][:size]

        def close(self):
            pass

    monkeypatch.setattr(launch, "HTTPConnection", lambda *args, **kwargs: LocalServer())
    assert launch.running_workspace(dict(scope=scope, public_key=key)) is expected


def test_royal_offline_resources():
    html = (FRONTEND / "index.html").read_text(encoding="utf8")
    css = (FRONTEND / "finale.css").read_text(encoding="utf8")
    for url in re.findall(r'(?:href|src)="([^"]+)"', html):
        assert url.startswith("/static/") and (FRONTEND / url.split("?")[0][8:]).is_file()
    for url in re.findall(r"url\(([^)]+)\)", css):
        assert (FRONTEND / url.strip("\"'")).is_file()
    sprite = ElementTree.parse(FRONTEND / "vendor/icons.svg")
    ids = {symbol.get("id") for symbol in sprite.getroot()}
    for path in FRONTEND.glob("*.js"):
        assert set(re.findall(r"glyph\(['\"]([\w-]+)", path.read_text(encoding="utf8"))) <= ids


def test_launcher_guard_applies_only_to_desktop_startup(monkeypatch):
    import importlib
    import sys

    monkeypatch.setattr(sys, "prefix", sys.base_prefix)
    importlib.reload(launch)
    with pytest.raises(SystemExit, match="project virtual environment"):
        launch.main()
