from unittest.mock import patch

import pytest

from judge import sandbox


class Lang:  # duck-typed stand-in for problems.Language
    code = "python"
    docker_image = "unused"
    compile_cmd = ""
    run_cmd = "python3 main.py"
    tl_multiplier = 1.0


@pytest.mark.parametrize("result, timed_out, want", [
    ("0000 0 10.00 10.02 900\n", False, [("3\n", "OK"), ("", "RE")]),  # runner died after test 1
    ("0000 0 10.00 10.02 900\n", True, [("3\n", "OK"), ("", "TLE")]),  # outer guard stopped the container
    (None, False, [("", "RE")]),  # container never got going
])
def test_run_cut_short_is_never_a_pass(tmp_path, result, timed_out, want):
    """The runner script stops early only after a failing test, so results that end
    after passing tests mean the container died under it: the next test fails."""
    def fake_run(cmd, stdin, timeout_s, name):
        if result is not None:
            (tmp_path / "out" / "0000.out").write_text("3\n")
            (tmp_path / "out" / "result").write_text(result)
        return None, 20, timed_out

    with patch("judge.sandbox._run", fake_run):
        res = sandbox.run_tests(Lang, str(tmp_path), ["1 2\n", "5 7\n", "0 0\n", "9 9\n"], 1000, 64)
    assert [(out, v) for out, v, _, _ in res] == want


def _lang(multiplier):
    return type("L", (Lang,), {"tl_multiplier": multiplier, "run_cmd": "./main"})


@pytest.mark.parametrize("tl_ms, multiplier, kill_after", [(1000, 1.0, 1), (1000, 1.5, 2), (2000, 3.0, 6), (300, 1.0, 1), (1500, 1.0, 2), (2500, 2.0, 5)])
def test_the_kill_timeout_is_the_limit_rounded_up_to_whole_seconds(tmp_path, tl_ms, multiplier, kill_after):
    """busybox `timeout` cuts a fraction off (1.80 killed at 1 s), which killed a run that was still inside its limit and called
    it MLE; the limit is rounded up instead and the exact limit is checked from the measured time."""
    def fake_run(cmd, stdin, timeout_s, name):
        return None, 20, False

    with patch("judge.sandbox._run", fake_run):
        sandbox.run_tests(_lang(multiplier), str(tmp_path), ["1\n"], tl_ms, 64)
    assert f"timeout -s KILL {kill_after} ./main" in (tmp_path / "run.sh").read_text()


@pytest.mark.parametrize("line, want", [
    ("0000 0 10.00 11.40 900\n", "OK"),     # 1.40 s of a 1.50 s limit
    ("0000 0 10.00 11.50 900\n", "OK"),     # exactly the limit
    ("0000 0 10.00 11.70 900\n", "TLE"),    # finished at 1.70 s: after the limit, before the whole-second kill
    ("0000 137 10.00 12.00 900\n", "TLE"),  # killed at 2 s
    ("0000 137 10.00 10.90 900\n", "MLE"),  # killed at 0.9 s: not the clock, the memory limit
    ("0000 1 10.00 10.20 900\n", "RE"),
])
def test_the_limit_is_checked_on_the_measured_time(tmp_path, line, want):
    def fake_run(cmd, stdin, timeout_s, name):
        (tmp_path / "out" / "0000.out").write_text("3\n")
        (tmp_path / "out" / "result").write_text(line)
        return None, 20, False

    with patch("judge.sandbox._run", fake_run):
        res = sandbox.run_tests(_lang(1.5), str(tmp_path), ["1\n"], 1000, 64)
    assert res[0][1] == want
