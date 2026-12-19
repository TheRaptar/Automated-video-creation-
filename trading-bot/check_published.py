"""Compare files written locally with the copies published on the workflow-reports branch (GitHub contents API, no cache)."""
import base64
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

REPO = os.environ.get("GITHUB_REPOSITORY", "TheRaptar/Automated-video-creation-")


def remote(path: str):
    req = Request(f"https://api.github.com/repos/{REPO}/contents/reports/{path}?ref=workflow-reports",
                  headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github.raw+json"})
    return urlopen(req, timeout=60).read()


def main(local: str, remote_dir: str, out: str) -> int:
    root = Path(local)
    rows, bad = [], 0
    for f in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = f"{remote_dir}/{f.relative_to(root).as_posix()}"
        want = hashlib.sha256(f.read_bytes()).hexdigest()[:12]
        got = "missing"
        for _ in range(4):
            try:
                got = hashlib.sha256(remote(rel)).hexdigest()[:12]
                break
            except Exception:
                time.sleep(5)
        ok = got == want
        bad += not ok
        rows.append(f"| {rel} | {f.stat().st_size:,} | {want} | {got} | {'PASS' if ok else 'FAIL'} |")
    md = ["# Published copies versus local files", "", "| File | Bytes | Local sha256 | Published sha256 | Result |", "|---|---|---|---|---|"] + rows
    Path(out).write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
