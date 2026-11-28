"""Guard against the dependency floors drifting back below known-advisory versions."""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(__file__))


def _floor(req_text, name):
    m = re.search(rf"^{re.escape(name)}(?:\[[^\]]*\])?\s*>=\s*([0-9.]+)", req_text, re.M)
    assert m, f"{name} has no >= floor"
    return tuple(int(x) for x in m.group(1).split("."))


def test_python_floors():
    req = open(os.path.join(ROOT, "bridge", "requirements.txt"), encoding="utf-8").read()
    assert _floor(req, "starlette") >= (1, 3, 1)
    assert _floor(req, "h11") >= (0, 16, 0)


def test_mcp_sdk_floor():
    pkg = json.load(open(os.path.join(ROOT, "channel", "package.json"), encoding="utf-8"))
    spec = pkg["dependencies"]["@modelcontextprotocol/sdk"]
    ver = tuple(int(x) for x in spec.lstrip("^~>=").split("."))
    assert ver >= (1, 32, 0)


# --- 1.0.2: review finding 3 (dependencies were fetched unpinned at every start) ---
def test_channel_lockfile_is_committed_and_start_is_frozen():
    assert os.path.isfile(os.path.join(ROOT, "channel", "bun.lock"))
    gi = open(os.path.join(ROOT, ".gitignore"), encoding="utf-8").read().splitlines()
    assert "bun.lock" not in [l.strip() for l in gi]
    pkg = json.load(open(os.path.join(ROOT, "channel", "package.json"), encoding="utf-8"))
    assert "--frozen-lockfile" in pkg["scripts"]["start"]


def test_python_lockfile_has_hashes_and_installer_requires_them():
    lock = open(os.path.join(ROOT, "bridge", "requirements.lock"), encoding="utf-8").read()
    pins = [l for l in lock.splitlines() if re.match(r"^[A-Za-z0-9_.\-\[\]]+==", l)]
    assert pins
    assert lock.count("--hash=sha256:") >= len(pins)
    for name in ("fastapi", "uvicorn", "starlette", "h11"):
        assert re.search(rf"^{name}(\[[^\]]*\])?==", lock, re.M), name
    inst = open(os.path.join(ROOT, "deploy", "install.sh"), encoding="utf-8").read()
    assert "--require-hashes" in inst and "requirements.lock" in inst
