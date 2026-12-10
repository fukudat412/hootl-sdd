"""品質の仕組み: 文言の機械チェック、削る工程（壊したら戻す）、画面を撮って見た目を見る、決まりの差し込み。"""

import sys

from hootl import guard, runner, standards
from hootl.config import load
from tests.test_harness import FAKE, project, run_cli, write_tasks  # noqa: F401


def go(repo, scenario, tasks):
    assert run_cli(repo, "import", str(write_tasks(repo, scenario, tasks))) == 0
    assert run_cli(repo, "run") == 0


def statuses(repo):
    from hootl.queue import Queue
    return {t.id: t.status for t in Queue(repo / ".hootl" / "state.db").all()}


def test_ai_slop_in_copy_is_sent_back(project):  # noqa: F811
    repo, scenario, prompts = project
    go(repo, scenario, [{"id": "T-001", "scenario": "slop"}])
    st = statuses(repo)
    assert st["T-001"] == "blocked"                       # 何度やっても言い回しが残る → 人へ
    text = prompts.read_text()
    assert "シームレス" in text and "中身のない形容" in text   # 差し戻しの理由が次の試行に渡っている


def test_copy_check_only_looks_at_copy_files_and_not_tests():
    pats = standards.slop_patterns(type("C", (), {"repo": __import__("pathlib").Path("/nonexistent")})())
    diff = ("+++ b/src/a.ts\n+const s = '様々な'\n+++ b/tests/a.test.tsx\n+expect('様々な')\n"
            "+++ b/src/page.tsx\n+<p>使うことができます</p>\n")
    r = guard.check([("M", "src/page.tsx")], diff, ["src/*"], [], ["tests/*"], [], [], "review",
                    pats, ["*.tsx", "*.md"])
    assert len(r.violations) == 1 and "ことができます" in r.violations[0]


def test_simplify_keeps_what_passes(project):  # noqa: F811
    repo, scenario, _ = project
    go(repo, scenario, [{"id": "T-001", "scenario": "simplify_shrink"}])
    assert statuses(repo)["T-001"] == "done"
    assert (repo / "src" / "T-001.txt").exists() and not (repo / "src" / "T-001-extra.txt").exists()


def test_simplify_that_breaks_is_reverted(project):  # noqa: F811
    repo, scenario, _ = project
    go(repo, scenario, [{"id": "T-001", "scenario": "simplify_break"}])
    assert statuses(repo)["T-001"] == "done"              # 実装は合格していたので、削る前の形で入る
    assert (repo / "src" / "T-001.txt").read_text() == "ok"
    assert list((repo / ".hootl").rglob("simplify-reverted.txt"))


def test_design_review_sees_screens_and_can_send_back(project):  # noqa: F811
    repo, scenario, prompts = project
    toml = repo / "hootl.toml"
    shot = ("import pathlib,sys; o=pathlib.Path(sys.argv[1]); o.mkdir(exist_ok=True); "
            "(o/'top-pc.png').write_bytes(b'png'); (o/'top-sp.png').write_bytes(b'png')")
    toml.write_text(toml.read_text() + f'''
[agents.designer]
cmd = ["{sys.executable}", "{FAKE}"]
[screens]
cmd = "{sys.executable} -c \\"{shot}\\" {{out}}"
globs = ["src/*"]
''')
    go(repo, scenario, [{"id": "T-001", "scenario": "design_fail_once"}])
    assert statuses(repo)["T-001"] == "done"              # 1回目は見た目で差し戻し、2回目で通る
    text = prompts.read_text()
    assert "=== designer T-001 1" in text and "390px で見出しがはみ出している" in text
    assert list((repo / ".hootl").rglob("screens/top-sp.png"))   # 撮った画像は控えに残る
    assert not (repo / ".hootl-screens").exists()          # main には入らない


def test_standards_reach_implementer_and_reviewer(project):  # noqa: F811
    repo, scenario, prompts = project
    go(repo, scenario, [{"id": "T-001"}])
    text = prompts.read_text()
    impl = text.split("=== implementer T-001 1")[1].split("===")[0]
    review = text.split("=== reviewer T-001 1")[1].split("===")[0]
    assert "先回りの抽象化" in impl and "シームレス" in impl and "主ボタンは1画面に1つ" in impl
    assert "N+1" in review and "AI っぽい言い回し" in review


def test_app_can_add_its_own_rules(project):  # noqa: F811
    repo, _, _ = project
    (repo / "docs" / "standards").mkdir(parents=True)
    (repo / "docs" / "standards" / "writing.md").write_text("- 「ユーザー」ではなく「受験者」と書く\n")
    (repo / "docs" / "standards" / "slop.toml").write_text('[[pattern]]\nre = "ユーザー"\nwhy = "受験者と書く"\n')
    cfg = load(repo / "hootl.toml")
    assert "受験者" in standards.text(cfg)
    assert any(rx.search("ユーザー") for rx, _ in standards.slop_patterns(cfg))


def test_screen_routes():
    changed = ["src/app/page.tsx", "src/app/(main)/settings/page.tsx", "src/app/items/[id]/page.tsx",
               "src/components/Button.tsx", "src/app/about/layout.tsx"]
    assert runner.screen_routes(changed) == ["/", "/settings"]
