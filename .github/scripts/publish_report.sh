#!/usr/bin/env bash
# usage: publish_report.sh <local report file> <file name under reports/ on the workflow-reports branch>
# Lets a report be read through the GitHub API without opening the Actions UI. Needs GH_TOKEN and contents: write.
set -euo pipefail
f="$1"; dest="reports/$2"; br="workflow-reports"
[ -f "$f" ] || { echo "no report at $f"; exit 0; }
repo="$GITHUB_REPOSITORY"
# Parallel runs write to the same branch, so a write can be rejected (409): re-read the file sha and retry.
for attempt in 1 2 3 4 5; do
  sha=$(gh api "repos/$repo/contents/$dest?ref=$br" --jq .sha 2>/dev/null) || sha=""
  args=(-X PUT "repos/$repo/contents/$dest" -f message="report: $2" -f branch="$br" -f content="$(base64 -w0 "$f")")
  [ -n "$sha" ] && args+=(-f sha="$sha")
  if gh api "${args[@]}" >/dev/null; then echo "published $dest"; exit 0; fi
  echo "publish attempt $attempt failed; retrying"
  sleep $((attempt * 3 + RANDOM % 5))
done
echo "could not publish $dest"; exit 1
