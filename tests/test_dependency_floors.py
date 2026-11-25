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
