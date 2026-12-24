"""The publisher's sitemap step, and when it runs. Nothing here reaches WordPress, Google or the live site."""
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "autopublish"))
ap = pytest.importorskip("autopublish")
alert_pm = pytest.importorskip("alert_pm")


@pytest.fixture
def world(tmp_path, monkeypatch):
    """One new post (2) beside one that is already live (1); the build and the live check can be steered."""
    w = NS(build=0, status=200, submits=0, state=tmp_path / "state.json", log=tmp_path / "log", posts=[1, 2])
    w.state.write_text(json.dumps({"live": {"1": "old"}, "attempts": {}, "given_up": {}}))
    monkeypatch.setattr(ap, "STATE", str(w.state))
    monkeypatch.setattr(ap, "LOG", str(w.log))
    monkeypatch.setattr(ap, "BUILD_LOG", str(tmp_path / "build"))
    monkeypatch.setattr(ap, "wp_client", lambda: NS(base="https://dev"))
    monkeypatch.setattr(ap, "all_posts", lambda wp, s: [] if s == "future" else
                        [{"id": i, "slug": f"p{i}", "link": f"https://dev/p{i}/"} for i in w.posts])
    monkeypatch.setattr(ap, "mem_available_kb", lambda: 9_000_000)
    monkeypatch.setattr(ap, "http_status", lambda url: w.status(url) if callable(w.status) else w.status)
    monkeypatch.setattr(ap.subprocess, "run", lambda *a, **k: NS(returncode=w.build))

    def submit():
        # saved first, so a run killed while talking to Google doesn't deploy the post again
        assert "2" in json.loads(w.state.read_text())["live"]
        w.submits += 1
    monkeypatch.setattr(ap, "submit_sitemap", submit)
    return w


def test_sent_once_when_a_post_goes_live(world):
    assert ap.run() == 0
    assert world.submits == 1
    assert "2" in json.loads(world.state.read_text())["live"]


def test_not_sent_when_nothing_is_new(world):
    world.posts = [1]
    assert ap.run() == 0
    assert world.submits == 0


@pytest.mark.parametrize("build,status", [(1, 200), (0, 404)])
def test_not_sent_when_the_deploy_failed(world, build, status):
    world.build, world.status = build, status
    assert ap.run() == 1
    assert world.submits == 0


def test_sent_when_only_some_posts_went_live(world):
    world.posts, world.status = [1, 2, 3], lambda url: 200 if "p2" in url else 404
    assert ap.run() == 1
    assert world.submits == 1


@pytest.fixture
def google(tmp_path, monkeypatch):
    """Replaces the call to gsc.py and collects the command and the log."""
    g = NS(cmd=None, answer=NS(returncode=0, stdout='{"ok": true}'), log=tmp_path / "log")

    def run(cmd, **kw):
        g.cmd = cmd
        if isinstance(g.answer, Exception):
            raise g.answer
        return g.answer
    monkeypatch.setattr(ap.subprocess, "run", run)
    monkeypatch.setattr(ap, "LOG", str(g.log))
    return g


def test_accepted(google):
    assert ap.submit_sitemap() is True
    assert google.cmd[1:] == [ap.GSC, "submit", "sc-domain:louie.se", "https://louie.se/sitemap.xml"]
    assert "sitemap sent" in google.log.read_text()


@pytest.mark.parametrize("answer", [
    NS(returncode=0, stdout='{"error": 403, "body": "no"}'),   # Google refuses, gsc.py still exits 0
    NS(returncode=1, stdout='{"ok": true}'),
    NS(returncode=0, stdout=""),                                # not JSON
    subprocess.TimeoutExpired("gsc.py", 60),
    FileNotFoundError(),
])
def test_a_failure_is_logged_and_never_raises(google, answer):
    google.answer = answer
    assert ap.submit_sitemap() is False
    assert "not accepted" in google.log.read_text()
    assert not alert_pm.BAD.search(google.log.read_text())   # a missed sitemap is no reason to wake anyone
