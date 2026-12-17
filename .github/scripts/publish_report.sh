#!/usr/bin/env bash
# usage: publish_report.sh <local report file> <file name under reports/ on the workflow-reports branch>
# Lets a report be read through the GitHub API without opening the Actions UI. Needs GH_TOKEN and contents: write.
set -euo pipefail
f="$1"; dest="reports/$2"; br="workflow-reports"
[ -f "$f" ] || { echo "no report at $f"; exit 0; }
repo="$GITHUB_REPOSITORY"
# Parallel runs write to the same branch, so a write can be rejected (409): re-read the file sha and retry.
body=$(mktemp)
trap 'rm -f "$body"' EXIT
for attempt in 1 2 3 4 5; do
  sha=$(gh api "repos/$repo/contents/$dest?ref=$br" --jq .sha 2>/dev/null) || sha=""
  # The body goes through a file: a large base64 string exceeds the per-argument limit (128 KiB).
  python3 - "$f" "report: $2" "$br" "$sha" > "$body" <<'PY'
import base64, json, sys
path, message, branch, sha = sys.argv[1:]
with open(path, "rb") as fh:
    data = {"message": message, "branch": branch, "content": base64.b64encode(fh.read()).decode()}
if sha:
    data["sha"] = sha
json.dump(data, sys.stdout)
PY
  if gh api -X PUT "repos/$repo/contents/$dest" --input "$body" >/dev/null; then echo "published $dest"; exit 0; fi
  echo "publish attempt $attempt failed; retrying"
  sleep $((attempt * 3 + RANDOM % 5))
done
echo "could not publish $dest"; exit 1
