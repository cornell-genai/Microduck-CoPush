"""The pod-side self-delete script (scripts/cloud/pod_selfdelete.sh), run here with a fake `runpodctl`: it must delete
the pod once the copy is marked verified, delete it anyway when the grace time runs out, and wait while a hold is set."""
import os
import shutil
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "cloud", "pod_selfdelete.sh")


def _setup(tmp_path):
    runs = tmp_path / "runs"
    fake = tmp_path / "bin"
    runs.mkdir()
    fake.mkdir()
    shutil.copy(SCRIPT, runs / "pod_selfdelete.sh")
    (fake / "runpodctl").write_text('#!/bin/sh\necho "$@" > "%s"\n' % (tmp_path / "called"))
    os.chmod(fake / "runpodctl", 0o755)
    env = dict(os.environ, PATH="%s:%s" % (fake, os.environ["PATH"]), RUNPOD_POD_ID="pod123", RUNPOD_API_KEY="not-a-real-key")
    return runs, env


def test_deletes_as_soon_as_the_copy_is_marked_verified(tmp_path):
    runs, env = _setup(tmp_path)
    (runs / "job.synced").write_text("")
    t = time.time()
    r = subprocess.run(["sh", str(runs / "pod_selfdelete.sh"), "job", "30"], env=env, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0 and time.time() - t < 5
    assert (tmp_path / "called").read_text().split() == ["remove", "pod", "pod123"]
    assert "copied back and verified" in r.stdout and "not-a-real-key" not in r.stdout + r.stderr


def test_deletes_when_the_grace_time_runs_out(tmp_path):
    runs, env = _setup(tmp_path)
    r = subprocess.run(["sh", str(runs / "pod_selfdelete.sh"), "job", "0"], env=env, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0 and (tmp_path / "called").read_text().split() == ["remove", "pod", "pod123"]
    assert "no answer from the Mac" in r.stdout


def test_waits_while_a_hold_is_set(tmp_path):
    runs, env = _setup(tmp_path)
    (runs / "job.hold").write_text("")
    p = subprocess.Popen(["sh", str(runs / "pod_selfdelete.sh"), "job", "0"], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(3)
    assert p.poll() is None and not (tmp_path / "called").exists()      # past the grace time, but held
    (runs / "job.hold").unlink()
    p.wait(timeout=30)
    assert (tmp_path / "called").read_text().split() == ["remove", "pod", "pod123"]


def test_run_remote_deletes_by_default():
    s = open(os.path.join(ROOT, "scripts", "cloud", "run_remote.sh")).read()
    assert "pod_selfdelete.sh" in s and "finish_pod.sh" in s and 'COPUSH_KEEP_POD:-0' in s
