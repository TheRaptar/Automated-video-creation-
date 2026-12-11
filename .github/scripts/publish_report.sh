#!/usr/bin/env bash
# usage: publish_report.sh <local report file> <file name under reports/ on the workflow-reports branch>
# Lets a report be read through the GitHub API without opening the Actions UI. Needs GH_TOKEN and contents: write.
set -euo pipefail
f="$1"; dest="reports/$2"; br="workflow-reports"
[ -f "$f" ] || { echo "no report at $f"; exit 0; }
repo="$GITHUB_REPOSITORY"
sha=$(gh api "repos/$repo/contents/$dest?ref=$br" --jq .sha 2>/dev/null || true)
args=(-X PUT "repos/$repo/contents/$dest" -f message="report: $2" -f branch="$br" -f content="$(base64 -w0 "$f")")
[ -n "$sha" ] && args+=(-f sha="$sha")
gh api "${args[@]}" >/dev/null && echo "published $dest"
