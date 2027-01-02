"""Regression tests for the e2e workstation retry loops (PR #3014, review round 1).

Reading ``$?`` directly after a failed ``if cond; then ...; fi`` yields
the if-statement's own exit status — ``0`` when the condition failed and
there is no ``else``. A retry loop that captured the inner command's
failure that way therefore exited 0 on total failure, silently turning
the e2e gate green in exactly the persistent-403 scenario it exists for.

Both shipped loops (the workstation Taskfile's minijinja install and the
e2e archlinux yay run) must capture the failure status in an ``else``
branch. These tests extract the shipped loop text from the repo files,
run it under bash with a stubbed inner command, and assert real exit
codes: persistent failure (exit 7) must surface as exit 7, and a
fail-then-succeed pattern must exit 0 after exactly one retry.

Run: PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv-hass/bin/python -m pytest tests/test_e2e_retry_loops.py -q
(the hass venv's HA pytest plugins register autouse fixtures that break
root-level tests when plugin autoload is on — same as test_cron_validity.py)
"""

import subprocess
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
TASKFILE = REPO_ROOT / ".taskfiles" / "workstation" / "Taskfile.yaml"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "e2e.yaml"


def _minijinja_loop() -> str:
    taskfile = yaml.safe_load(TASKFILE.read_text())
    cmds = taskfile["tasks"]["generic-linux"]["cmds"]
    script = next(
        cmd["cmd"]
        for cmd in cmds
        if isinstance(cmd, dict)
        and "gh_release_install budimanjojo/talhelper" in cmd.get("cmd", "")
    )
    start = script.index("for attempt in 1 2 3; do")
    end = script.index("\ndone", start) + len("\ndone")
    loop = script[start:end]
    assert "else" in loop and "rc=$?" in loop, (
        "minijinja retry loop lost its else-branch status capture"
    )
    return loop


def _arch_loop() -> str:
    workflow = yaml.safe_load(WORKFLOW.read_text())
    step = next(
        step
        for step in workflow["jobs"]["archlinux"]["steps"]
        if step.get("name") == "Test Arch dependencies"
    )
    run = step["run"]
    start = run.index("rc=1\n")
    end = run.index('exit "$rc"', start) + len('exit "$rc"')
    loop = run[start:end]
    assert "else" in loop and "rc=$?" in loop, (
        "arch retry loop lost its else-branch status capture"
    )
    return loop


def _run_loop(loop: str, stub: str) -> subprocess.CompletedProcess:
    # sleep is stubbed out: the shipped loops back off 10s/20s between
    # attempts, which would make these tests crawl.
    harness = f"set -u\nsleep() {{ :; }}\n\n{stub}\n\n{loop}\n"
    return subprocess.run(
        ["bash", "-c", harness], capture_output=True, text=True, timeout=60
    )


def test_minijinja_loop_persistent_failure_exits_nonzero():
    result = _run_loop(_minijinja_loop(), "minijinja_install() { return 7; }")
    assert result.returncode == 7, (
        f"persistent failure must exit 7, got {result.returncode}\n"
        f"stderr:\n{result.stderr}"
    )
    assert "minijinja install failed after 3 attempts (exit 7)" in result.stderr


def test_minijinja_loop_retries_then_succeeds():
    stub = (
        "attempts=0\n"
        "minijinja_install() { attempts=$((attempts + 1)); "
        '[ "$attempts" -ge 2 ] && return 0; return 7; }'
    )
    result = _run_loop(_minijinja_loop(), stub)
    assert result.returncode == 0, (
        f"fail-then-succeed must exit 0, got {result.returncode}\n"
        f"stderr:\n{result.stderr}"
    )
    # exactly one retry message, then success on attempt 2
    assert result.stderr.count("failed (exit 7)") == 1


def test_arch_loop_persistent_failure_exits_nonzero():
    result = _run_loop(_arch_loop(), "sudo() { return 7; }")
    assert result.returncode == 7, (
        f"persistent failure must exit 7, got {result.returncode}\n"
        f"stderr:\n{result.stderr}"
    )
    assert "arch deps attempt 3/3 failed (exit 7)" in result.stderr


def test_arch_loop_retries_then_succeeds():
    stub = (
        "attempts=0\n"
        "sudo() { attempts=$((attempts + 1)); "
        '[ "$attempts" -ge 2 ] && return 0; return 7; }'
    )
    result = _run_loop(_arch_loop(), stub)
    assert result.returncode == 0, (
        f"fail-then-succeed must exit 0, got {result.returncode}\n"
        f"stderr:\n{result.stderr}"
    )
    assert result.stderr.count("failed (exit 7)") == 1
