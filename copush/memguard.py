"""The worker cap set by scripts/rl.sh from the memory free on the computer (MEMGUARD_MAX_WORKERS).

rl.sh measures what is available before a job starts, keeps a reserve for the rest of the computer and exports the
number of simulator workers that fit. Every worker pool goes through cap_workers so a script never asks for more.
"""
import os


def cap_workers(requested: int, what: str = "workers") -> int:
    """min(requested, MEMGUARD_MAX_WORKERS); says so once when it lowers the number. No cap when the variable is unset."""
    n = int(requested)
    cap = os.environ.get("MEMGUARD_MAX_WORKERS", "").strip()
    if not cap:
        return n
    c = max(1, int(cap))
    if n > c:
        print(f"memguard: {what} reduced from {n} to {c} (MEMGUARD_MAX_WORKERS, set by scripts/rl.sh from free memory)", flush=True)
        return c
    return n
