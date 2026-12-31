"""The memory watchdog (scripts/guard/memwatch.sh) stops a job that passes its limits and leaves a normal one alone."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WATCH = os.path.join(ROOT, "scripts", "guard", "memwatch.sh")
LEAK = "import time\nx = []\nwhile True:\n    x.append(bytearray(40 * 1024 * 1024)); time.sleep(0.05)\n"
HOLD = "import time\nx = bytearray(300 * 1024 * 1024)\ntime.sleep({s})\n"


def _job(code, per, total, tmp, n=1):
    """n processes running code in one new process group, watched with the given limits (GB) -> (processes, watchdog)."""
    first = subprocess.Popen([sys.executable, "-c", code], process_group=0)
    rest = [subprocess.Popen([sys.executable, "-c", code], process_group=first.pid) for _ in range(n - 1)]
    w = subprocess.Popen(["sh", WATCH, str(first.pid), str(per), str(total), str(tmp), "1"], stderr=subprocess.PIPE, text=True)
    return [first] + rest, w


def test_a_leaking_process_is_stopped_with_a_message_and_a_log_line(tmp_path):
    (tmp_path / "runs").mkdir()
    procs, w = _job(LEAK, 0.4, 100, tmp_path)
    assert procs[0].wait(timeout=60) != 0
    err = w.communicate(timeout=30)[1]
    assert "MEMORY GUARD" in err and "per-process limit" in err
    assert "MEMORY GUARD" in (tmp_path / "runs" / "memguard.log").read_text()


def test_the_job_total_is_limited_too(tmp_path):
    procs, w = _job(HOLD.format(s=60), 100, 0.5, tmp_path, n=3)   # 3 x 0.3 GB: each under 100 GB, together over 0.5 GB
    assert all(p.wait(timeout=60) != 0 for p in procs)
    assert "job limit" in w.communicate(timeout=30)[1]


def test_a_normal_job_is_left_alone_and_the_watchdog_exits_with_it(tmp_path):
    procs, w = _job(HOLD.format(s=4), 2, 4, tmp_path)
    assert procs[0].wait(timeout=30) == 0
    assert w.wait(timeout=30) == 0 and "MEMORY GUARD" not in w.stderr.read()


def test_rl_sh_starts_the_watchdog_once_per_job():
    sh = open(os.path.join(ROOT, "scripts", "rl.sh")).read()
    assert "memwatch.sh" in sh and "COPUSH_MEM_WATCH" in sh and "COPUSH_MEM_LIMIT_GB" in sh


# ── the system memory guard (scripts/guard/memlib.sh, memguard.sh, memcheck.sh and the rl.sh pre-check) ─────────────

import re
import time

LIB = os.path.join(ROOT, "scripts", "guard", "memlib.sh")
MON = os.path.join(ROOT, "scripts", "guard", "memguard.sh")
RLSH = os.path.join(ROOT, "scripts", "rl.sh")
SLEEP = "import time\ntime.sleep(300)\n"


def _clean_env(**more):
    """The test's own guard settings; the outer job's (pytest may itself run under rl.sh) must not leak in."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("MEMGUARD")}
    return {**env, "MEMGUARD_DRY_NOTIFY": "1", **more}


def _sh(*args, env=None, timeout=90, script=LIB):
    return subprocess.run(["sh", script, *args], capture_output=True, text=True, timeout=timeout, env=_clean_env(**(env or {})))


def _stopped(proc):
    """Did our child stop (SIGSTOP)? Uses waitpid, which cannot hang on a paging machine the way ps can."""
    pid, status = os.waitpid(proc.pid, os.WUNTRACED | os.WNOHANG)
    return pid == proc.pid and os.WIFSTOPPED(status)


def _continued(proc):
    pid, status = os.waitpid(proc.pid, os.WCONTINUED | os.WNOHANG)
    return pid == proc.pid and os.WIFCONTINUED(status)


def _wait_for(pred, timeout, every=0.5):
    end = time.time() + timeout
    while time.time() < end:
        if pred():
            return True
        time.sleep(every)
    return pred()


def _guard_env(tmp_path, fake, **more):
    return {"MEMGUARD_FAKE_FILE": str(fake), "MEMGUARD_INTERVAL_S": "1", "MEMGUARD_RESERVE_GB": "4",
            "MEMGUARD_WARN_SPACING_S": "0", "MEMGUARD_SWAP_WINDOW_S": "4", "MEMGUARD_DRY_NOTIFY": "1",
            "MEMGUARD_NOTIFY_LOG": str(tmp_path / "notify.log"), "MEMGUARD_LOG": str(tmp_path / "guard.log"), **more}


def test_worker_count_from_mocked_memory_numbers():
    w = lambda *a: _sh("workers-for", *a).stdout.strip()                                     # noqa: E731
    assert w("9.5", "4", "8") == "5"          # (9.5 - 4) / 1.1 = 5
    assert w("20", "4", "8") == "8"           # never more than the script asked for
    assert w("4.5", "4", "8") == "0"          # not even one worker fits
    assert w("5.1", "4", "8") == "1"
    assert w("6.2", "4", "8", "2.0") == "1"   # a bigger per-worker size
    assert w("1", "4", "8") == "0"            # never negative
    sys.path.insert(0, ROOT)
    from copush.memguard import cap_workers
    os.environ.pop("MEMGUARD_MAX_WORKERS", None)
    assert cap_workers(8) == 8
    os.environ["MEMGUARD_MAX_WORKERS"] = "3"
    try:
        assert cap_workers(8) == 3 and cap_workers(2) == 2 and cap_workers(0) == 0
    finally:
        del os.environ["MEMGUARD_MAX_WORKERS"]


def test_real_measurements_are_numbers_and_a_pressure_level():
    assert float(_sh("avail").stdout) > 0
    assert float(_sh("swap").stdout) >= 0
    assert _sh("pressure").stdout.strip() in ("normal", "warn", "critical")
    top = _sh("top", "5").stdout.strip().splitlines()
    assert 1 <= len(top) <= 5 and all(l.endswith(" GB") or "unavailable" in l for l in top)
    status = _sh("status", "8").stdout
    assert "available for new work" in status and "would get" in status


def test_fake_run_gets_a_warning_a_pause_and_a_resume(tmp_path):
    fake = tmp_path / "fake"
    fake.write_text("10 1 normal\nChrome 4.1 GB\nSlack 1.0 GB\nCode 0.9 GB\n")
    job = subprocess.Popen([sys.executable, "-c", SLEEP], process_group=0)
    env = _clean_env(**_guard_env(tmp_path, fake))
    mon = subprocess.Popen(["sh", MON, str(job.pid), ROOT], env=env)
    notify, guard = tmp_path / "notify.log", tmp_path / "guard.log"
    try:
        time.sleep(3)
        assert not notify.exists()                                                  # plenty of memory: quiet
        fake.write_text("3 1 normal\nChrome 4.1 GB\nSlack 1.0 GB\nCode 0.9 GB\n")   # under the 4 GB reserve: warning
        assert _wait_for(lambda: notify.exists() and "[warn]" in notify.read_text(), 6)
        text = notify.read_text()
        assert "memory low" in text and "Chrome 4.1 GB, Slack 1.0 GB, Code 0.9 GB" in text
        assert not _stopped(job)
        fake.write_text("1.5 1 normal\nChrome 4.1 GB\n")                              # under half the reserve: pause
        assert _wait_for(lambda: "PAUSED" in guard.read_text(), 6)
        assert _wait_for(lambda: _stopped(job), 3)
        assert "[critical]" in notify.read_text() and "paused" in notify.read_text()
        fake.write_text("5 1 normal\nChrome 4.1 GB\n")                                # back above the reserve
        assert _wait_for(lambda: "RESUMED" in guard.read_text(), 8)                  # 2 good checks in a row
        assert _wait_for(lambda: _continued(job), 3)
        assert "resumed" in notify.read_text()
        n_warn = notify.read_text().count("[warn]")
        fake.write_text("10 4.5 normal\nChrome 4.1 GB\n")                             # swap up 3.5 GB in the window
        assert _wait_for(lambda: notify.read_text().count("[warn]") > n_warn, 6)
        fake.write_text("10 4.5 critical\nChrome 4.1 GB\n")                           # critical pressure, 2 in a row
        assert _wait_for(lambda: guard.read_text().count("PAUSED") == 2, 8)
        assert _wait_for(lambda: _stopped(job), 3)
        fake.write_text("10 4.5 normal\nChrome 4.1 GB\n")
        assert _wait_for(lambda: guard.read_text().count("RESUMED") == 2, 8)
        assert _wait_for(lambda: _continued(job), 3)
    finally:
        job.kill()
        job.wait(timeout=10)
    assert mon.wait(timeout=10) == 0
    log = guard.read_text()
    assert "monitor stopped" in log and re.search(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d  PAUSED", log, re.M)


def _other_copush_job_running():
    """True if a CoPush training or evaluation is running (then no memory-allocating test). pgrep gets 10 s: on a
    machine paging hard it can hang, and then we also do not run."""
    try:
        r = subprocess.run(["pgrep", "-f", "scripts/rl/(stage|train|run_)"], capture_output=True, text=True, timeout=10)
    except subprocess.TimeoutExpired:
        return True
    return r.returncode == 0


def test_a_job_that_really_allocates_memory_is_paused_and_resumed(tmp_path):
    """A sleeper job is watched while a second process we start (its own group, so the pause cannot freeze it) really
    allocates memory, 100 MB of random bytes at a time (ones or zeros would just be compressed away), until the monitor
    pauses the job; it then frees everything and the job resumes."""
    import pytest
    if _other_copush_job_running():
        pytest.skip("a CoPush training or evaluation is running; the allocation test waits for it")
    avail = float(_sh("avail").stdout)
    if avail < 6.5:                       # the pause comes at about half of what is free now, and macOS holds "available"
        # near 2.6 GB by swapping (seen 2026-12-31: started at 5.0 GB, stayed at 2.6 while swap grew 5 GB, no pause)
        pytest.skip(f"only {avail} GB available; the allocation test needs about 6.5 GB free")
    reserve = round(avail - 0.5, 2)       # the warning after a 0.5 GB drop; the pause once available is under half of this
    stop = tmp_path / "free-now"
    most = 100                            # at most 10 GB: macOS reclaims other apps' pages first, so "available" falls slowly
    code = ("import os, time\nchunks = []\nwhile not os.path.exists(%r) and len(chunks) < %d:\n"
            "    chunks.append(os.urandom(100 * 1024 * 1024)); time.sleep(0.2)\n"      # random: the compressor cannot shrink it\n"
            "del chunks\ntime.sleep(40)\n" % (str(stop), most))                # then free and wait
    job = subprocess.Popen([sys.executable, "-c", SLEEP], process_group=0)
    env = _clean_env(**_guard_env(tmp_path, tmp_path / "no-fake-file", MEMGUARD_RESERVE_GB=str(reserve),
                                  MEMGUARD_SWAP_WINDOW_S="60", MEMGUARD_SWAP_GROWTH_GB="1000"))
    mon = subprocess.Popen(["sh", MON, str(job.pid), ROOT], env=env)
    alloc = subprocess.Popen([sys.executable, "-c", code], process_group=0)
    notify, guard = tmp_path / "notify.log", tmp_path / "guard.log"
    try:
        assert _wait_for(lambda: guard.exists() and "PAUSED" in guard.read_text(), 90), "no pause: " + guard.read_text()
        stop.write_text("free")
        assert _wait_for(lambda: _stopped(job), 5)
        assert notify.exists() and "[warn]" in notify.read_text() and "[critical]" in notify.read_text()
        assert _wait_for(lambda: "RESUMED" in guard.read_text(), 90), "no resume: " + guard.read_text()
        assert _wait_for(lambda: _continued(job), 5)
        assert "resumed" in notify.read_text()
    finally:
        stop.write_text("free")
        for p in (alloc, job):
            if p.poll() is None:
                os.kill(p.pid, 18)                       # SIGCONT, then stop a process we started
                p.kill()
                p.wait(timeout=10)
    assert mon.wait(timeout=10) == 0


def test_rl_sh_refuses_to_start_when_memory_does_not_fit_or_pressure_is_critical(tmp_path):
    fake = tmp_path / "fake"
    for stats in ("2 1 normal\nChrome 9 GB\n", "20 1 critical\nChrome 9 GB\n"):
        fake.write_text(stats)
        r = _sh("-c", "print('ran')", env=_guard_env(tmp_path, fake), script=RLSH)
        assert r.returncode == 75 and "ran" not in r.stdout
        assert "not started" in r.stderr and "biggest apps" in r.stderr and "Chrome 9 GB" in r.stderr
        assert "[critical]" in (tmp_path / "notify.log").read_text()


def test_rl_sh_sizes_the_worker_pool_and_reports_finished_or_crashed(tmp_path):
    fake = tmp_path / "fake"
    fake.write_text("9.5 1 normal\n")
    env = _guard_env(tmp_path, fake, MEMGUARD_STATUS_MIN_S="0")
    r = _sh("-c", "import os; print(os.environ['MEMGUARD_MAX_WORKERS'])", env=env, script=RLSH)
    assert r.returncode == 0 and r.stdout.strip() == "5" and "up to 5 evaluation workers" in r.stderr
    assert "[status]" in (tmp_path / "notify.log").read_text() and "finished" in (tmp_path / "notify.log").read_text()
    r = _sh("-c", "raise SystemExit(3)", env=env, script=RLSH)
    assert r.returncode == 3
    assert "crashed (exit code 3" in (tmp_path / "notify.log").read_text()
    env["MEMGUARD_STATUS_MIN_S"] = "3600"                                        # short runs stay quiet
    (tmp_path / "notify.log").unlink()
    assert _sh("-c", "pass", env=env, script=RLSH).returncode == 0 and not (tmp_path / "notify.log").exists()
    env["MEMGUARD"] = "off"
    r = _sh("-c", "import os; print(os.environ.get('MEMGUARD_MAX_WORKERS', 'none'))", env=env, script=RLSH)
    assert r.returncode == 0 and r.stdout.strip() == "none"


def test_default_reserve_is_2_5_gb_and_one_worker_is_enough_to_start(tmp_path):
    fake = tmp_path / "fake"
    env = {k: v for k, v in _guard_env(tmp_path, fake).items() if k != "MEMGUARD_RESERVE_GB"}      # the default reserve
    assert _sh("workers-for", "3.6", "2.5", "8").stdout.strip() == "1"
    assert _sh("workers-for", "3.5", "2.5", "8").stdout.strip() == "0"
    fake.write_text("3.7 1 normal\nChrome 9 GB\n")                     # the reserve plus one worker: starts, with 1 worker
    r = _sh("-c", "import os; print('ran', os.environ['MEMGUARD_MAX_WORKERS'])", env=env, script=RLSH)
    assert r.returncode == 0 and "ran 1" in r.stdout and "2.5 GB kept" in r.stderr + r.stdout
    fake.write_text("3.5 1 normal\nChrome 9 GB\n")                     # just under: refused
    assert _sh("-c", "print('ran')", env=env, script=RLSH).returncode == 75


def test_voice_only_when_a_run_is_paused_by_default(tmp_path):
    log = tmp_path / "notify.log"
    env = {"MEMGUARD_NOTIFY_LOG": str(log)}
    for level, msg in (("critical", "refused"), ("warn", "low"), ("info", "resumed"), ("status", "finished")):
        _sh("notify", level, msg, env=env)
    assert "NOTIFY [critical] refused" in log.read_text() and "VOICE" not in log.read_text()     # refusals and warnings: silent
    _sh("notify", "critical", "run paused", "speak", env=env)           # what the monitor sends when it pauses a run
    assert "VOICE [critical] run paused" in log.read_text()
    _sh("notify", "critical", "never", "speak", env=dict(env, MEMGUARD_VOICE="off"))
    _sh("notify", "warn", "everything", env=dict(env, MEMGUARD_VOICE="all"))
    text = log.read_text()
    assert "VOICE [warn] everything" in text and "VOICE [critical] never" not in text


def test_notification_channels_once_with_a_dummy_message():
    """The banner and the voice really fire (not dry). Phone and iMessage only if their variables are set."""
    import pytest
    env = _clean_env(MEMGUARD_VOICE="all", MEMGUARD_BANNER="on")
    del env["MEMGUARD_DRY_NOTIFY"]
    for k in ("MEMGUARD_NTFY_TOPIC", "MEMGUARD_IMESSAGE_TO"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    r = subprocess.run(["sh", LIB, "notify", "info", "CoPush memory guard test: banner and voice"],
                       capture_output=True, text=True, timeout=60, env=env)
    assert r.returncode == 0
    if not os.environ.get("MEMGUARD_NTFY_TOPIC"):
        pytest.skip("MEMGUARD_NTFY_TOPIC not set: phone channel not tested; iMessage " +
                    ("tested" if os.environ.get("MEMGUARD_IMESSAGE_TO") else "not tested either"))
