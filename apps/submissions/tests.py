from unittest.mock import patch

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.contests.models import Contest, ContestProblem, Participation
from apps.problems.models import Language, Problem, TestCase

from .models import Submission, TestResult, UserProblemSolved


@pytest.fixture
def python(db):
    return Language.objects.create(code="python", name="Python 3", docker_image="codearena-judge-python",
                                   run_cmd="python3 main.py", tl_multiplier=3.0)


@pytest.fixture
def problem(db):
    author = User.objects.create_user("teacher", password="x")
    p = Problem.objects.create(slug="a-plus-b", title="A + B", statement_md="x", author=author, tl_ms=1000,
                               points=10)
    TestCase.objects.create(problem=p, input="1 2\n", expected="3\n", is_sample=True, order=0)
    TestCase.objects.create(problem=p, input="5 7\n", expected="12\n", order=1)
    return p


@pytest.fixture
def user(db):
    return User.objects.create_user("ali", password="x")


def test_submit_requires_login(client, problem, python):
    r = client.post(reverse("submissions:submit", args=[problem.slug]), {"language": "python", "source": "x"})
    assert r.status_code == 302 and r.url.startswith(reverse("login"))


@patch("apps.submissions.views.django_rq.enqueue")
def test_submit_creates_pending_and_enqueues(enqueue, client, problem, python, user):
    client.force_login(user)
    r = client.post(reverse("submissions:submit", args=[problem.slug]),
                    {"language": "python", "source": "print(1)"})
    s = Submission.objects.get()
    assert r.status_code == 302 and r.url == reverse("submissions:detail", args=[s.pk])  # straight to the result
    assert s.verdict == "PENDING" and s.user == user and s.total == 0
    enqueue.assert_called_once()
    assert enqueue.call_args.args[1] == s.pk


@patch("apps.submissions.views.django_rq.enqueue")
def test_submit_during_running_contest_tags_submission_and_skips_points(enqueue, client, problem, python, user):
    problem.is_public = False
    problem.save()
    contest = Contest.objects.create(
        title="Sprint", start=timezone.now() - timezone.timedelta(minutes=5),
        end=timezone.now() + timezone.timedelta(minutes=55))
    ContestProblem.objects.create(contest=contest, problem=problem, label="A", points=100)
    Participation.objects.create(user=user, contest=contest)
    client.force_login(user)
    client.post(reverse("submissions:submit", args=[problem.slug]), {"language": "python", "source": "x"})
    s = Submission.objects.get()
    assert s.contest == contest


@patch("apps.submissions.views.django_rq.enqueue")
def test_submit_rejected_when_ip_prefix_no_longer_matches(enqueue, client, problem, python, user):
    problem.is_public = False
    problem.save()
    contest = Contest.objects.create(
        title="Sprint", start=timezone.now() - timezone.timedelta(minutes=5),
        end=timezone.now() + timezone.timedelta(minutes=55), allowed_ip_prefix="10.0.")
    ContestProblem.objects.create(contest=contest, problem=problem, label="A", points=100)
    Participation.objects.create(user=user, contest=contest)
    client.force_login(user)
    r = client.post(reverse("submissions:submit", args=[problem.slug]),
                    {"language": "python", "source": "x"}, REMOTE_ADDR="192.168.1.1")
    assert r.status_code == 400
    assert Submission.objects.count() == 0


def test_submit_rejects_empty_source(client, problem, python, user):
    client.force_login(user)
    r = client.post(reverse("submissions:submit", args=[problem.slug]), {"language": "python", "source": "  "})
    assert r.status_code == 400 and Submission.objects.count() == 0


def test_detail_only_owner(client, problem, python, user):
    s = Submission.objects.create(user=user, problem=problem, language=python, source="x")
    other = User.objects.create_user("vali", password="x")
    client.force_login(other)
    assert client.get(reverse("submissions:detail", args=[s.pk])).status_code == 404
    client.force_login(user)
    assert client.get(reverse("submissions:detail", args=[s.pk])).status_code == 200


def test_status_partial_polls_until_terminal(client, problem, python, user):
    s = Submission.objects.create(user=user, problem=problem, language=python, source="x")
    client.force_login(user)
    r = client.get(reverse("submissions:status", args=[s.pk]))
    assert b'hx-trigger="every 1500ms [!document.hidden]"' in r.content
    s.verdict, s.mem_kb = "AC", 9216
    s.save()
    r = client.get(reverse("submissions:status", args=[s.pk]))
    assert b"hx-trigger" not in r.content and b'ca7-vhero is-ac' in r.content
    assert b"9 MB" in r.content


def test_status_compact_poll_stays_compact(client, problem, python, user):
    """Problem-page sidebar polls with ?compact=1: once terminal it must not grow the test grid."""
    s = Submission.objects.create(user=user, problem=problem, language=python, source="x", verdict="RUNNING")
    client.force_login(user)
    r = client.get(reverse("submissions:status", args=[s.pk]) + "?compact=1")
    assert b"?compact=1" in r.content  # next poll keeps the flag
    tc = problem.testcases.first()
    TestResult.objects.create(submission=s, testcase=tc, verdict="WA")
    s.verdict, s.passed, s.total = "WA", 0, 2
    s.save()
    compact = client.get(reverse("submissions:status", args=[s.pk]) + "?compact=1").content
    full = client.get(reverse("submissions:status", args=[s.pk])).content
    assert b"ca-test-WA" not in compact and b"ca-verdict-bad" in compact
    assert "Noto‘g‘ri javob 1-testda" in compact.decode()  # Codeforces' "Wrong answer on test 1"
    assert b'class="ca7-vhero is-bad"' in full and b"ca-test-WA" not in full


def test_tables_print_the_verdict_code_and_keep_the_words_for_the_tooltip(client, problem, python, user):
    Submission.objects.create(user=user, problem=problem, language=python, source="x", verdict="WA", passed=2, total=5)
    Submission.objects.create(user=user, problem=problem, language=python, source="x", verdict="AC", passed=5, total=5)
    client.force_login(user)
    html = client.get(reverse("submissions:mine")).content.decode()
    # the judge stops at the first failing test: 2 passed, so it fell on the 3rd
    assert ('<span class="ca-vd is-bad"><code translate="no">WA</code>Noto‘g‘ri javob</span>'
            '<span class="ca-vd-at">3-testda</span>') in html
    assert '<span class="ca-vd is-ac"><code translate="no">AC</code>Qabul qilindi</span>' in html


def test_ole_verdict_shows_as_output_limit(client, problem, python, user):
    Submission.objects.create(user=user, problem=problem, language=python, source="x", verdict="WA")
    s = Submission.objects.create(user=user, problem=problem, language=python, source="x", verdict="OLE",
                                  total=2)
    TestResult.objects.create(submission=s, testcase=problem.testcases.first(), verdict="OLE")
    client.force_login(user)
    status = client.get(reverse("submissions:status", args=[s.pk])).content
    assert b'class="ca7-vhero is-warn"' in status and "Chiqish juda katta" in status.decode()
    assert '<code translate="no">OLE</code>Chiqish juda katta' in status.decode()  # the test row
    mine = client.get(reverse("submissions:mine") + "?verdict=OLE")
    assert list(mine.context["subs"]) == [s] and ("OLE", "Chiqish juda katta") in mine.context["verdicts"]
    detail = client.get(reverse("problems:detail", args=[problem.slug])).content
    assert b'OLE: ["warn", "scissors", "Chiqish juda katta"]' in detail and b"Chiqish hajmi chegarasi oshdi." in detail


@patch("apps.submissions.views.django_rq.get_queue")
def test_trial_runs_samples_without_a_submission(get_queue, client, problem, python, user):
    get_queue.return_value.enqueue.return_value.id = "job1"
    client.force_login(user)
    r = client.post(reverse("submissions:trial", args=[problem.slug]), {"language": "python", "source": "x"})
    assert r.json() == {"id": "job1"}
    get_queue.assert_called_with("run")
    args, kwargs = get_queue.return_value.enqueue.call_args
    assert args[1:4] == ("python", "x", ["1 2\n"]) and args[4] == ["3\n"]  # samples only
    assert kwargs["meta"] == {"user_id": user.pk}
    assert not Submission.objects.exists()


@patch("apps.submissions.views.django_rq.get_queue")
def test_trial_custom_stdin_has_no_expected(get_queue, client, problem, python, user):
    get_queue.return_value.enqueue.return_value.id = "job1"
    client.force_login(user)
    client.post(reverse("submissions:trial", args=[problem.slug]), {"language": "python", "source": "x", "stdin": "9 9"})
    args = get_queue.return_value.enqueue.call_args.args
    assert args[3] == ["9 9"] and args[4] is None


@patch("apps.submissions.views.django_rq.get_queue")
def test_trial_status_is_private(get_queue, client, problem, user):
    job = get_queue.return_value.fetch_job.return_value
    job.meta = {"user_id": user.pk + 1}
    client.force_login(user)
    assert client.get(reverse("submissions:trial_status", args=["job1"])).status_code == 404
    job.meta = {"user_id": user.pk}
    job.get_status.return_value = "finished"
    job.return_value.return_value = {"verdict": "AC", "log": "", "cases": [], "total": 1}
    assert client.get(reverse("submissions:trial_status", args=["job1"])).json()["verdict"] == "AC"


@patch("judge.runner.sandbox.run_tests", return_value=[("3\n", "OK", 5, 1024), ("7\n", "OK", 6, 1024)])
@patch("judge.runner.sandbox.compile", return_value=(True, ""))
def test_run_trial_marks_each_sample(compile_, run_tests, python):
    from judge.runner import run_trial
    r = run_trial("python", "x", ["1 2\n", "3 3\n"], ["3\n", "6\n"], 1000, 256)
    assert r["verdict"] == "WA" and r["total"] == 2
    assert [c["verdict"] for c in r["cases"]] == ["AC", "WA"]
    run_tests.return_value = [("3\n", "OK", 5, 1024)]
    custom = run_trial("python", "x", ["1 2\n"], None, 1000, 256)
    assert custom["verdict"] == "OK" and custom["cases"][0]["expected"] is None


@patch("judge.runner.sandbox.run_tests")
@patch("judge.runner.sandbox.compile", return_value=(True, ""))
def test_runner_ac(compile_, run_tests, problem, python, user):
    from judge.runner import run_submission
    run_tests.return_value = [("3\n", "OK", 10, 2048), ("12\n", "OK", 12, 1024)]
    s = Submission.objects.create(user=user, problem=problem, language=python, source="x")
    run_submission(s.pk)
    s.refresh_from_db()
    assert s.verdict == "AC" and s.passed == 2 and s.total == 2 and s.exec_ms == 12 and s.mem_kb == 2048
    assert s.results.count() == 2


@patch("judge.runner.sandbox.run_tests")
@patch("judge.runner.sandbox.compile", return_value=(True, ""))
def test_runner_wa_stops_early(compile_, run_tests, problem, python, user):
    from judge.runner import run_submission
    run_tests.return_value = [("4\n", "OK", 10, 1024), ("12\n", "OK", 12, 1024)]
    s = Submission.objects.create(user=user, problem=problem, language=python, source="x")
    run_submission(s.pk)
    s.refresh_from_db()
    assert s.verdict == "WA" and s.passed == 0 and s.total == 2
    assert s.results.get().verdict == "WA"


@patch("judge.runner.sandbox.run_tests")
@patch("judge.runner.sandbox.compile", return_value=(False, "SyntaxError"))
def test_runner_ce(compile_, run_tests, problem, python, user):
    from judge.runner import run_submission
    s = Submission.objects.create(user=user, problem=problem, language=python, source="x")
    run_submission(s.pk)
    s.refresh_from_db()
    assert s.verdict == "CE" and s.compile_log == "SyntaxError"
    run_tests.assert_not_called()


@patch("judge.runner.sandbox.run_tests", return_value=[("", "TLE", 3100, 1024)])
@patch("judge.runner.sandbox.compile", return_value=(True, ""))
def test_runner_tle(compile_, run_tests, problem, python, user):
    from judge.runner import run_submission
    s = Submission.objects.create(user=user, problem=problem, language=python, source="x")
    run_submission(s.pk)
    s.refresh_from_db()
    assert s.verdict == "TLE"


@patch("judge.runner.sandbox.run_tests", return_value=[])
@patch("judge.runner.sandbox.compile", return_value=(True, ""))
def test_runner_runs_tests_in_their_order(compile_, run_tests, problem, python, user):
    from judge.runner import run_submission
    TestCase.objects.create(problem=problem, input="first\n", expected="x\n", order=-1)
    s = Submission.objects.create(user=user, problem=problem, language=python, source="x")
    run_submission(s.pk)
    assert run_tests.call_args.args[2] == ["first\n", "1 2\n", "5 7\n"]


@patch("judge.runner.sandbox.run_tests", return_value=[])
@patch("judge.runner.sandbox.compile", return_value=(True, ""))
def test_runner_output_limit_leaves_room_for_big_answers(compile_, run_tests, problem, python, user):
    from judge import sandbox
    from judge.runner import run_submission
    s = Submission.objects.create(user=user, problem=problem, language=python, source="x")
    run_submission(s.pk)
    assert run_tests.call_args.kwargs["output_limit"] == sandbox.DEFAULT_OUTPUT_LIMIT
    big = "x" * (9 * 1024 * 1024)
    TestCase.objects.create(problem=problem, input="0\n", expected=big, order=2)
    s = Submission.objects.create(user=user, problem=problem, language=python, source="x")
    run_submission(s.pk)
    assert run_tests.call_args.kwargs["output_limit"] == 2 * (len("3\n") + len("12\n") + len(big))


# --- practice points: spec §2 step 5 says first AC per (user, problem) awards
# problem.points once, via a UserProblemSolved row. Not in the original task
# brief text; added here since judge.runner is exactly where AC is decided.

@patch("judge.runner.sandbox.run_tests")
@patch("judge.runner.sandbox.compile", return_value=(True, ""))
def test_runner_first_ac_awards_practice_points(compile_, run_tests, problem, python, user):
    from judge.runner import run_submission
    run_tests.return_value = [("3\n", "OK", 10, 1024), ("12\n", "OK", 12, 1024)]
    s = Submission.objects.create(user=user, problem=problem, language=python, source="x")
    run_submission(s.pk)
    user.refresh_from_db()
    assert user.practice_points == problem.points
    assert UserProblemSolved.objects.filter(user=user, problem=problem, first_ac_submission=s).exists()


@patch("judge.runner.sandbox.run_tests")
@patch("judge.runner.sandbox.compile", return_value=(True, ""))
def test_runner_second_ac_does_not_award_points_again(compile_, run_tests, problem, python, user):
    from judge.runner import run_submission
    run_tests.side_effect = [[("3\n", "OK", 10, 1024), ("12\n", "OK", 12, 1024)], [("3\n", "OK", 10, 1024), ("12\n", "OK", 12, 1024)]]
    s1 = Submission.objects.create(user=user, problem=problem, language=python, source="x")
    run_submission(s1.pk)
    s2 = Submission.objects.create(user=user, problem=problem, language=python, source="x")
    run_submission(s2.pk)
    user.refresh_from_db()
    assert user.practice_points == problem.points
    assert UserProblemSolved.objects.filter(user=user, problem=problem).count() == 1


@patch("judge.runner.sandbox.run_tests")
@patch("judge.runner.sandbox.compile", return_value=(True, ""))
def test_runner_wa_awards_no_points(compile_, run_tests, problem, python, user):
    from judge.runner import run_submission
    run_tests.return_value = [("4\n", "OK", 10, 1024)]
    s = Submission.objects.create(user=user, problem=problem, language=python, source="x")
    run_submission(s.pk)
    user.refresh_from_db()
    assert user.practice_points == 0


@patch("judge.runner.sandbox.run_tests")
@patch("judge.runner.sandbox.compile", return_value=(True, ""))
def test_runner_contest_ac_awards_no_practice_points(compile_, run_tests, problem, python, user):
    """spec §2 step 5: practice points are awarded on AC 'outside contest' only."""
    from judge.runner import run_submission
    contest = Contest.objects.create(title="Sprint", start=timezone.now(), end=timezone.now() + timezone.timedelta(hours=1))
    run_tests.return_value = [("3\n", "OK", 10, 1024), ("12\n", "OK", 12, 1024)]
    s = Submission.objects.create(user=user, problem=problem, contest=contest, language=python, source="x")
    run_submission(s.pk)
    s.refresh_from_db()
    user.refresh_from_db()
    assert s.verdict == "AC"
    assert user.practice_points == 0
    assert not UserProblemSolved.objects.filter(user=user, problem=problem).exists()


@patch("judge.runner.sandbox.run_tests")
@patch("judge.runner.sandbox.compile", return_value=(True, ""))
def test_runner_retry_while_running_does_not_duplicate_results(compile_, run_tests, problem, python, user):
    """RQ retry of a RUNNING submission must clear prior TestResults and finish once."""
    from apps.submissions.models import TestResult
    from judge.runner import run_submission

    s = Submission.objects.create(
        user=user, problem=problem, language=python, source="x", verdict="RUNNING")
    # Simulate a crashed prior attempt that left a partial result row.
    TestResult.objects.create(
        submission=s, testcase=problem.testcases.first(), verdict="AC", exec_ms=5)
    run_tests.return_value = [("3\n", "OK", 10, 1024), ("12\n", "OK", 12, 1024)]

    run_submission(s.pk)
    s.refresh_from_db()
    assert s.verdict == "AC"
    assert s.results.count() == 2

    # Terminal retry is a no-op (no duplicate rows).
    run_submission(s.pk)
    s.refresh_from_db()
    assert s.verdict == "AC"
    assert s.results.count() == 2


@pytest.mark.parametrize("compiled, run, verdict", [
    ((False, "error: expected ';'"), [], "CE"),
    ((True, ""), [("4\n", "OK", 10, 1024)], "WA"),
])
def test_rejudged_ac_that_now_fails_loses_its_solve(compiled, run, verdict, problem, python, user):
    """A rejudge resets an AC to PENDING. Whatever the new verdict, CE included, the runner
    must move the solve, the points and the contest standings."""
    from django.core.cache import cache

    from apps.submissions.solves import refresh_solves
    from judge.runner import run_submission

    contest = Contest.objects.create(title="Past", start=timezone.now() - timezone.timedelta(hours=3),
                                     end=timezone.now() - timezone.timedelta(hours=2), published_at=timezone.now())
    s = Submission.objects.create(user=user, problem=problem, contest=contest, language=python, source="x",
                                  verdict="AC")
    refresh_solves(problem.pk, [user.pk])
    user.refresh_from_db()
    assert user.practice_points == 10
    cache.set(f"contest-standings-{contest.pk}", "stale")
    Submission.objects.filter(pk=s.pk).update(verdict="PENDING")  # what the rejudge view does

    with (patch("judge.runner.sandbox.compile", return_value=compiled),
          patch("judge.runner.sandbox.run_tests", return_value=run)):
        run_submission(s.pk)

    s.refresh_from_db()
    user.refresh_from_db()
    assert s.verdict == verdict
    assert not UserProblemSolved.objects.filter(user=user).exists() and user.practice_points == 0
    assert cache.get(f"contest-standings-{contest.pk}") is None


@pytest.fixture
def sql_lang(db):
    return Language.objects.create(code="sql", name="SQL (SQLite)", docker_image="-", run_cmd="-")


@pytest.fixture
def sql_problem(db):
    from apps.problems.models import SQLDataset

    author = User.objects.create_user("teacher2", password="x")
    p = Problem.objects.create(slug="older-than-21", title="21+", statement_md="x", author=author,
                               kind=Problem.Kind.SQL, tl_ms=1000, points=10)
    SQLDataset.objects.create(
        problem=p,
        schema_sql="CREATE TABLE users(id INTEGER, name TEXT, age INTEGER);",
        seed_sql="INSERT INTO users VALUES (1,'ali',20),(2,'vali',25),(3,'guli',22);",
        expected_result="guli\nvali",
    )
    return p


def test_runner_sql_ac(sql_problem, sql_lang, user):
    from judge.runner import run_submission
    s = Submission.objects.create(user=user, problem=sql_problem, language=sql_lang,
                                  source="SELECT name FROM users WHERE age > 21")
    run_submission(s.pk)
    s.refresh_from_db()
    assert s.verdict == "AC" and s.passed == 1 and s.total == 1
    assert s.results.count() == 0
    user.refresh_from_db()
    assert user.practice_points == 10


def test_runner_sql_wa(sql_problem, sql_lang, user):
    from judge.runner import run_submission
    s = Submission.objects.create(user=user, problem=sql_problem, language=sql_lang,
                                  source="SELECT name FROM users")
    run_submission(s.pk)
    s.refresh_from_db()
    assert s.verdict == "WA"


def test_runner_sql_hidden_check_data_fails_a_hardcoded_answer(sql_problem, sql_lang, user):
    from judge.runner import run_submission
    ds = sql_problem.sql_dataset
    ds.check_seed_sql = "INSERT INTO users VALUES (1,'sobir',30),(2,'nodir',18);"
    ds.check_expected_result = "sobir\n"
    ds.save()
    hardcoded = Submission.objects.create(user=user, problem=sql_problem, language=sql_lang,
                                          source="SELECT 'guli' UNION SELECT 'vali'")
    honest = Submission.objects.create(user=user, problem=sql_problem, language=sql_lang,
                                       source="SELECT name FROM users WHERE age > 21")
    run_submission(hardcoded.pk)
    run_submission(honest.pk)
    hardcoded.refresh_from_db()
    honest.refresh_from_db()
    assert (hardcoded.verdict, hardcoded.passed, hardcoded.total) == ("WA", 1, 2)
    assert (honest.verdict, honest.passed, honest.total) == ("AC", 2, 2)


def test_runner_sql_ordered_problem_needs_the_order(sql_problem, sql_lang, user):
    from judge.runner import run_submission
    ds = sql_problem.sql_dataset
    ds.ordered = True
    ds.save()
    wrong = Submission.objects.create(user=user, problem=sql_problem, language=sql_lang,
                                      source="SELECT name FROM users WHERE age > 21 ORDER BY name DESC")
    right = Submission.objects.create(user=user, problem=sql_problem, language=sql_lang,
                                      source="SELECT name FROM users WHERE age > 21 ORDER BY name")
    run_submission(wrong.pk)
    run_submission(right.pk)
    assert Submission.objects.get(pk=wrong.pk).verdict == "WA"
    assert Submission.objects.get(pk=right.pk).verdict == "AC"


def test_sql_trial_answers_with_the_result_table(client, sql_problem, sql_lang, user):
    client.force_login(user)
    url = reverse("submissions:trial", args=[sql_problem.slug])
    r = client.post(url, {"language": "sql", "source": "SELECT name, age FROM users WHERE age > 21"})
    body = r.json()
    assert body["done"] and body["sql"] and body["verdict"] == "WA"  # two columns, one expected
    assert body["columns"] == ["name", "age"] and sorted(body["rows"]) == [["guli", "22"], ["vali", "25"]]
    assert body["expected"] == [["guli"], ["vali"]]
    assert client.post(url, {"source": "SELECT name FROM users WHERE age > 21"}).json()["verdict"] == "AC"
    assert client.post(url, {"source": "DELETE FROM users"}).json()["verdict"] == "RE"
    assert not Submission.objects.exists()


def test_runner_sql_denies_write_query(sql_problem, sql_lang, user):
    from judge.runner import run_submission
    s = Submission.objects.create(user=user, problem=sql_problem, language=sql_lang,
                                  source="DELETE FROM users")
    run_submission(s.pk)
    s.refresh_from_db()
    assert s.verdict == "RE"


def test_submit_and_detail_render_for_sql_problem(client, sql_problem, sql_lang, user):
    with patch("apps.submissions.views.django_rq.enqueue"):
        client.force_login(user)
        r = client.post(reverse("submissions:submit", args=[sql_problem.slug]),
                        {"language": "sql", "source": "SELECT name FROM users"})
        assert r.status_code == 302
    s = Submission.objects.get(problem=sql_problem)
    assert client.get(reverse("submissions:detail", args=[s.pk])).status_code == 200


def test_problem_detail_shows_schema_not_testcase_samples(client, sql_problem, sql_lang):
    r = client.get(reverse("problems:detail", args=[sql_problem.slug]))
    assert r.status_code == 200
    assert b"CREATE TABLE users" in r.content
    assert b"Jadval tuzilishi" in r.content


def test_mine_paginates_at_50(client, problem, python, user):
    Submission.objects.bulk_create([
        Submission(user=user, problem=problem, language=python, source="x") for _ in range(55)
    ])
    client.force_login(user)
    r = client.get(reverse("submissions:mine"))
    assert r.status_code == 200
    assert len(r.context["subs"]) == 50
    assert r.context["subs"].paginator.num_pages == 2


def test_status_page_shows_everyone_but_never_a_contests_problems_or_others_code(client, problem, python, user):
    from apps.contests.models import Contest, ContestProblem

    other = User.objects.create_user("other", password="x")
    theirs = Submission.objects.create(user=other, problem=problem, language=python, source="x", verdict="AC")
    mine = Submission.objects.create(user=user, problem=problem, language=python, source="x", verdict="WA")
    hidden = Problem.objects.create(slug="held", title="Held", statement_md="x", is_public=True, author=other)
    Submission.objects.create(user=other, problem=hidden, language=python, source="x", verdict="AC")
    now = timezone.now()
    upcoming = Contest.objects.create(title="U", start=now + timezone.timedelta(days=1), end=now + timezone.timedelta(days=2))
    ContestProblem.objects.create(contest=upcoming, problem=hidden, label="A", order=0)

    r = client.get(reverse("submissions:mine"))  # guests see the board too
    assert list(r.context["subs"]) == [mine, theirs]
    client.force_login(user)
    assert list(client.get(reverse("submissions:mine")).context["subs"]) == [mine]  # signed in: your own tries first
    body = client.get(reverse("submissions:mine") + "?mine=0").content.decode()  # "Hamma": everyones
    assert reverse("submissions:detail", args=[mine.pk]) in body
    assert reverse("submissions:detail", args=[theirs.pk]) not in body and ">other<svg class=\"ca-pg" in body  # the name, then its step badge
    assert list(client.get(reverse("submissions:mine") + "?mine=1").context["subs"]) == [mine]


@patch("apps.submissions.views.django_rq.enqueue")
def test_submit_rate_limited_after_max_per_window(enqueue, client, problem, python, user):
    from django.core.cache import cache
    from apps.submissions.views import RATE_LIMIT_MAX

    cache.clear()
    client.force_login(user)
    for _ in range(RATE_LIMIT_MAX):
        r = client.post(reverse("submissions:submit", args=[problem.slug]), {"language": "python", "source": "x"})
        assert r.status_code == 302
    r = client.post(reverse("submissions:submit", args=[problem.slug]), {"language": "python", "source": "x"})
    assert r.status_code == 429
    cache.clear()


# ---- solves & practice points (apps.submissions.solves) -----------------------------

def _solve(user, problem):
    return (UserProblemSolved.objects.filter(user=user, problem=problem)
            .values_list("first_ac_submission_id", flat=True).first())


def test_contest_ac_counts_after_publish_unless_disqualified(problem, python, user):
    from apps.submissions.solves import refresh_solves
    contest = Contest.objects.create(title="Past", start=timezone.now() - timezone.timedelta(hours=3),
                                     end=timezone.now() - timezone.timedelta(hours=2))
    ContestProblem.objects.create(contest=contest, problem=problem, label="A")
    part = Participation.objects.create(user=user, contest=contest)
    contest_ac = Submission.objects.create(user=user, problem=problem, contest=contest, language=python,
                                           source="x", verdict="AC")
    refresh_solves(problem.pk, [user.pk])
    assert _solve(user, problem) is None  # not published yet

    contest.published_at = timezone.now()
    contest.save()
    refresh_solves(problem.pk)
    user.refresh_from_db()
    assert _solve(user, problem) == contest_ac.pk and user.practice_points == 10

    part.disqualified = True
    part.save()
    refresh_solves(problem.pk, [user.pk])
    user.refresh_from_db()
    assert _solve(user, problem) is None and user.practice_points == 0

    practice_ac = Submission.objects.create(user=user, problem=problem, language=python, source="x",
                                            verdict="AC")
    refresh_solves(problem.pk, [user.pk])
    assert _solve(user, problem) == practice_ac.pk  # a practice AC still counts

    part.disqualified = False
    part.save()
    refresh_solves(problem.pk, [user.pk])
    assert _solve(user, problem) == contest_ac.pk  # the earliest eligible AC again


def test_solve_follows_verdict_changes(problem, python, user):
    from apps.submissions.solves import refresh_solves
    first, second = [Submission.objects.create(user=user, problem=problem, language=python, source="x",
                                               verdict="AC") for _ in range(2)]
    refresh_solves(problem.pk, [user.pk])
    assert _solve(user, problem) == first.pk
    Submission.objects.filter(pk=first.pk).update(verdict="WA")  # e.g. a rejudge after a test fix
    refresh_solves(problem.pk, [user.pk])
    assert _solve(user, problem) == second.pk
    Submission.objects.filter(pk=second.pk).update(verdict="WA")
    refresh_solves(problem.pk)  # everyone: also clears rows with no eligible AC left
    user.refresh_from_db()
    assert _solve(user, problem) is None and user.practice_points == 0


def test_points_are_frozen_at_the_solve_and_skip_own_problems(problem, python, user):
    from apps.submissions.solves import refresh_solves, sync_practice_points
    own = Problem.objects.create(slug="own", title="Own", statement_md="x", author=user, points=50)
    for p in (problem, own):
        Submission.objects.create(user=user, problem=p, language=python, source="x", verdict="AC")
        refresh_solves(p.pk, [user.pk])
    user.refresh_from_db()
    assert _solve(user, own) is not None and user.practice_points == 10  # solved, but no points for own
    Problem.objects.filter(pk=problem.pk).update(points=40)  # the price moves later...
    sync_practice_points()
    user.refresh_from_db()
    assert user.practice_points == 10  # ...what was earned does not
    late = User.objects.create_user("late", password="x")
    Submission.objects.create(user=late, problem=problem, language=python, source="x", verdict="AC")
    refresh_solves(problem.pk, [late.pk])
    late.refresh_from_db()
    assert late.practice_points == 40  # a later solve is frozen at the price of its day


@patch("apps.submissions.views.django_rq.enqueue")
def test_contest_submit_records_device_ip_and_tracker_time(enqueue, client, problem, python, user):
    problem.is_public = False
    problem.save()
    contest = Contest.objects.create(
        title="Sprint", start=timezone.now() - timezone.timedelta(minutes=5),
        end=timezone.now() + timezone.timedelta(minutes=55))
    ContestProblem.objects.create(contest=contest, problem=problem, label="A", points=100)
    seen = timezone.now() - timezone.timedelta(seconds=20)
    Participation.objects.create(user=user, contest=contest, last_seen_at=seen)
    client.force_login(user)
    client.post(reverse("submissions:submit", args=[problem.slug]),
                {"language": "python", "source": "x", "device": "dev-1"}, REMOTE_ADDR="10.1.2.3")
    s = Submission.objects.get()
    assert (s.device, s.ip, s.tracker_seen_at) == ("dev-1", "10.1.2.3", seen)


@patch("apps.submissions.views.django_rq.enqueue")
def test_practice_submit_keeps_no_tracker_time(enqueue, client, problem, python, user):
    client.force_login(user)
    client.post(reverse("submissions:submit", args=[problem.slug]), {"language": "python", "source": "x"})
    s = Submission.objects.get()
    assert s.tracker_seen_at is None and s.device == ""


def test_an_accept_shows_where_its_time_stands_among_the_others(client, problem, python, user):
    """LeetCode's "faster than N%": the share of the other accepted runs (same problem, same language) that were
    slower, ties counted half; nothing until five others exist, and only for an accept."""
    def ac(who, ms, verdict="AC"):
        return Submission.objects.create(user=who, problem=problem, language=python, source="x",
                                         verdict=verdict, exec_ms=ms, mem_kb=4096, passed=1, total=1)

    mine = ac(user, 40)
    others = [User.objects.create_user(f"u{i}", password="x") for i in range(5)]
    for who, ms in zip(others[:4], (20, 40, 60, 80)):
        ac(who, ms)
    client.force_login(user)
    assert client.get(reverse("submissions:detail", args=[mine.pk])).context["beats"] is None  # four: too few
    ac(others[4], 100)
    beats = client.get(reverse("submissions:detail", args=[mine.pk])).context["beats"]
    assert beats["n"] == 5 and beats["time"] == 100 * (3 + 0.5) / 5  # 60, 80, 100 slower; 40 a tie
    assert sum(b["me"] for b in beats["bars"]) == 1
    wrong = ac(user, 10, verdict="WA")
    assert client.get(reverse("submissions:detail", args=[wrong.pk])).context["beats"] is None


@pytest.mark.django_db
def test_a_refused_submit_is_a_page_with_the_way_back_not_bare_text(client, python, problem):
    client.force_login(User.objects.create_user("ali", password="x"))
    r = client.post(reverse("submissions:submit", args=[problem.slug]), {"language": python.code, "source": ""})
    assert r.status_code == 400  # the code is what it was; the body is now a page
    page = r.content.decode()
    assert "Yechim yuborilmadi" in page and "Kod bo‘sh yoki juda katta" in page and problem.slug in page


@pytest.mark.django_db
def test_only_a_first_accepted_solve_makes_a_streak_day(python, problem):
    from datetime import timedelta
    from apps.problems.quests import quest_dates
    from .solves import refresh_solves
    problem.difficulty = "easy"
    problem.is_public = True
    problem.save()
    u = User.objects.create_user("ali", password="x")
    first = timezone.now() - timedelta(days=3)
    for when in (first, first + timedelta(days=2)):  # the second AC is a re-submit two days later
        s = Submission.objects.create(user=u, problem=problem, language=python, source="x", verdict="AC")
        Submission.objects.filter(pk=s.pk).update(created=when)
    refresh_solves(problem.pk)
    assert quest_dates(u)["easy"] == {timezone.localtime(first).date()}


@pytest.mark.django_db
def test_a_duel_win_over_someone_who_did_not_play_is_a_walkover(python):
    from apps.classroom.duel_badges import duel_stats, walkovers
    from apps.classroom.models import Duel, DuelAnswer, DuelQuestion
    from apps.problems.quests import quest_dates
    a, b = (User.objects.create_user(n, password="x") for n in ("a", "b"))
    now = timezone.now()
    q = DuelQuestion.objects.create(key="q1", language="python", level="easy", kind="output", code="print(1)", answer="1")
    d = Duel.objects.create(challenger=a, opponent=b, language="python", questions=[q.pk], status=Duel.Status.FINISHED,
                            winner=a, started_at=now, ends_at=now, opponent_started_at=now, opponent_ends_at=now)
    DuelAnswer.objects.create(duel=d, user=a, index=0, question=q, answer="1", correct=True, shown_at=now, answered_at=now)
    assert walkovers([d], a) == {d.pk}  # b answered nothing
    assert duel_stats(a)["wins"] == 0 and quest_dates(a)["duel"] == set()


@pytest.mark.django_db
def test_the_workspace_submit_by_fetch_answers_with_json_not_a_redirect(client, python, problem):
    client.force_login(User.objects.create_user("ali", password="x"))
    with patch("apps.submissions.views.django_rq.enqueue"):
        r = client.post(reverse("submissions:submit", args=[problem.slug]),
                        {"language": python.code, "source": "print(3)"}, headers={"X-Fetch": "1"})
    j = r.json()
    assert r.status_code == 200 and j["url"].startswith("/submissions/") and j["status"].endswith("/status/")
    r = client.post(reverse("submissions:submit", args=[problem.slug]), {"language": python.code, "source": ""},
                    headers={"X-Fetch": "1"})
    assert r.status_code == 400 and "Kod bo‘sh" in r.json()["error"]


@pytest.mark.django_db
def test_a_guest_can_try_the_samples_but_not_submit_and_is_limited(client, python, problem):
    problem.is_public = True
    problem.save()
    url = reverse("submissions:guest_trial", args=[problem.slug])
    with patch("apps.submissions.views.django_rq.get_queue") as queue:
        queue.return_value.enqueue.return_value.id = "job1"
        r = client.post(url, {"language": python.code, "source": "print(3)"})
        assert r.status_code == 200 and r.json() == {"id": "job1"}
        for _ in range(8):
            r = client.post(url, {"language": python.code, "source": "print(3)"})
    assert r.status_code == 429
    assert client.post(reverse("submissions:submit", args=[problem.slug]), {"language": python.code, "source": "x"}).status_code == 302  # login


@pytest.mark.django_db
def test_the_status_card_counts_tests_while_the_judge_runs(client, python, problem):
    from django.core.cache import cache
    u = User.objects.create_user("ali", password="x")
    for i in range(3):
        TestCase.objects.create(problem=problem, input=f"{i}\n", expected="1\n", order=10 + i)
    s = Submission.objects.create(user=u, problem=problem, language=python, source="x", verdict="RUNNING")
    client.force_login(u)
    cache.set(f"judge-progress:{s.pk}", 3, 60)
    page = client.get(reverse("submissions:status", args=[s.pk])).content.decode()
    assert '<b class="tabular">3</b> / 5 test tekshirildi' in page  # 2 problem tests + 3 added
    cache.set(f"judge-progress:{s.pk}", 4, 60)
    assert '<b class="tabular">4</b>' in client.get(reverse("submissions:status", args=[s.pk])).content.decode()


@pytest.mark.django_db
def test_a_finished_card_shows_usage_against_the_limits_not_a_row_of_ticks(client, python, problem):
    u = User.objects.create_user("ali", password="x")
    s = Submission.objects.create(user=u, problem=problem, language=python, source="x", verdict="AC", passed=2, total=2,
                                  exec_ms=119, mem_kb=9 * 1024)
    client.force_login(u)
    page = client.get(reverse("submissions:status", args=[s.pk])).content.decode()
    assert "ca7-vstrip" not in page and "119 ms" in page and "9 MB" in page and "ca7-meter-bar" in page and "/ 3000 ms" in page


@pytest.mark.django_db
def test_the_attempts_tab_exists_before_the_first_attempt_and_refreshes(client, python, problem):
    u = User.objects.create_user("ali", password="x")
    problem.is_public = True
    problem.save()
    client.force_login(u)
    page = client.get(reverse("problems:detail", args=[problem.slug])).content.decode()
    assert 'id="tab-doc-mine"' in page and "hali urinish yubormagansiz" in page
    Submission.objects.create(user=u, problem=problem, language=python, source="x", verdict="WA")
    part = client.get(reverse("problems:my_attempts", args=[problem.slug])).content.decode()
    assert 'data-n="1"' in part and "WA" in part
