import django
from django.conf import settings

if not settings.configured:
    settings.configure(DEFAULT_CHARSET="utf-8", USE_TZ=True)
    django.setup()

from django.http import HttpResponse, StreamingHttpResponse  # noqa: E402

from netbox_isc_dhcp.middleware import inject_badge  # noqa: E402


def html(body='<html><body><div class="container-fluid tab-content py-3"><p>x</p></div></body></html>'):
    return HttpResponse(body, content_type="text/html; charset=utf-8")


def test_badge_inserted_before_body_end_and_length_updated():
    r = html()
    r["Content-Length"] = str(len(r.content))
    out = inject_badge(r)
    text = out.content.decode()
    assert text.index("tab-content") < text.index("isc-dhcp-version") < text.index("<p>x</p>")
    assert "text-end" in text
    assert "ISC DHCP v" in text
    assert out["Content-Length"] == str(len(out.content))


def test_badge_not_added_twice():
    out = inject_badge(inject_badge(html()))
    assert out.content.decode().count("isc-dhcp-version") == 1


def test_non_html_and_errors_untouched():
    assert b"isc-dhcp" not in inject_badge(HttpResponse("{}", content_type="application/json")).content
    assert b"isc-dhcp" not in inject_badge(HttpResponse("<body></body>", status=403, content_type="text/html")).content
    assert not hasattr(inject_badge(StreamingHttpResponse(["a"])), "content")


def test_unknown_layout_falls_back_to_body_end():
    out = inject_badge(html("<html><body><p>x</p></body></html>")).content.decode()
    assert out.index("isc-dhcp-version") < out.index("</body>")


def test_page_without_body_untouched():
    assert b"isc-dhcp" not in inject_badge(html("<p>fragment</p>")).content


def test_requirement_line_matches_installed_build(monkeypatch):
    from netbox_isc_dhcp import version

    vcs = {"vcs": "git", "requested_revision": "1.0.0", "commit_id": "abc"}
    monkeypatch.setattr(version, "_direct_url", lambda: {"url": "https://example.com/p.git", "vcs_info": vcs})
    text = inject_badge(html()).content.decode()
    assert "/opt/netbox/local_requirements.txt" in text
    assert "netbox-isc-dhcp @ git+https://example.com/p.git@1.0.0" in text
    del vcs["requested_revision"]
    assert version.requirement_line().endswith("@abc")
    monkeypatch.setattr(version, "_direct_url", lambda: {})
    assert "isc-dhcp-requirement" not in inject_badge(html()).content.decode()


def test_requirement_check_looks_only_at_own_line(tmp_path):
    from netbox_isc_dhcp.version import requirement_check

    line = "netbox-isc-dhcp @ git+https://example.com/p.git@1.0.0"
    f = tmp_path / "req.txt"
    for text, state in [
        (f"other-plugin==2\n  {line}  # mine\nnetbox-isc-dhcp-extra==1\n", "ok"),
        ("other-plugin==2\n# " + line + "\n", "missing"),
        (line.replace("1.0.0", "0.9") + "\n", "differs"),
        (line + "\nnetbox_isc_dhcp==1.0\n", "differs"),
    ]:
        f.write_text(text)
        assert requirement_check(line, str(f))[0] == state
    f.write_text("git+https://user:secret@example.com/p.git@1\nnetbox-isc-dhcp @ git+https://tok@example.com/p.git@1\n")
    state, found = requirement_check(line, str(f))
    assert state == "differs" and "tok@" not in found and "secret" not in found
    assert requirement_check(line, str(tmp_path / "none"))[0] == "unreadable"
