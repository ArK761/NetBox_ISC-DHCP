"""Plugin version and the git commit it was installed from (pip VCS installs record it)."""
import json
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


def label() -> str:
    c = commit_id()
    return f"ISC DHCP v{__version__}" + (f" · {c}" if c else "")
