"""Plugin version and the git commit it was installed from (pip VCS installs record it)."""
import json
import re
from importlib import metadata

from . import __version__


REQUIREMENTS_PATH = "/opt/netbox/local_requirements.txt"


def _direct_url() -> dict:
    try:
        raw = metadata.distribution("netbox-isc-dhcp").read_text("direct_url.json")
        return json.loads(raw) if raw else {}
    except Exception:
        return {}


def commit_id() -> str:
    return (_direct_url().get("vcs_info") or {}).get("commit_id", "")


def requirement_line() -> str:
    """The local_requirements.txt line that makes upgrade.sh install exactly this build (empty if not from git)."""
    d = _direct_url()
    vcs = d.get("vcs_info") or {}
    ref = vcs.get("requested_revision") or vcs.get("commit_id")
    if not (d.get("url") and ref and vcs.get("vcs")):
        return ""
    return f"netbox-isc-dhcp @ {vcs['vcs']}+{d['url']}@{ref}"


def requirement_check(line: str, path: str = REQUIREMENTS_PATH) -> tuple:
    """(state, found) for our own line only: ok | differs | missing | unreadable. Never writes; other lines are ignored."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            rows = [re.sub(r"(^|\s)#.*$", "", r).strip() for r in f]
    except OSError:
        return "unreadable", ""
    url = line.split("+", 1)[-1].rsplit("@", 1)[0]
    own = [r for r in rows if re.match(r"netbox[-_.]isc[-_.]dhcp(?![\w.-])", r, re.I) or url in r]
    if not own:
        return "missing", ""
    squash = lambda r: "".join(r.split())  # noqa: E731
    if len(own) == 1 and squash(own[0]) == squash(line):
        return "ok", ""
    return "differs", " | ".join(re.sub(r"//[^/@\s]+@", "//***@", r) for r in own)  # hide a token in the URL


def label() -> str:
    c = commit_id()
    return f"ISC DHCP v{__version__}" + (f" · {c}" if c else "")
