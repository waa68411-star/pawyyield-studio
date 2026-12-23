#!/usr/bin/env bash
# Run from the clean, committed release checkout. No force pushes or proxy changes.
set -euo pipefail
cd "$(dirname "$0")/.."
owner=waa68411-star
repo="$owner/pawyyield-studio"
url="https://github.com/$repo"
pages="https://$owner.github.io/pawyyield-studio/"
api="repos/$repo"
export GH_HOST=github.com GH_PROMPT_DISABLED=1
test "$(git branch --show-current)" = main
test -z "$(git status --porcelain)"
python3 scripts/check_release.py
node --test tests/test_engine.mjs
if [[ "$(gh api user --jq .login)" != "$owner" ]]; then
  echo "Expected the project owner's authenticated GitHub CLI account." >&2
  exit 1
fi
if ! visibility=$(gh api "$api" --jq .visibility 2>&1); then
  if [[ "$visibility" != *"HTTP 404"* ]]; then
    echo "Could not confirm repository status on the default route." >&2
    exit 1
  fi
  gh repo create "$repo" --public --description "PawYield Studio | On-device rescue visibility and fundraising sandbox"
elif [[ "$visibility" != public ]]; then
  echo "The existing project is not public. Stopping." >&2
  exit 1
fi
git -c credential.helper= -c 'credential.helper=!gh auth git-credential' push "$url.git" HEAD:refs/heads/main
if ! mode=$(gh api "$api/pages" --jq .build_type 2>&1); then
  [[ "$mode" == *"HTTP 404"* ]] || { echo "Could not inspect Pages." >&2; exit 1; }
  gh api --silent --method POST "$api/pages" -f build_type=workflow
elif [[ "$mode" != workflow ]]; then
  gh api --silent --method PUT "$api/pages" -f build_type=workflow
fi
sha=$(git rev-parse HEAD)
latest_run() {
  gh run list --repo "$repo" --commit "$sha" --event workflow_dispatch --limit 1 --json databaseId --jq '.[0].databaseId // empty'
}
before=$(latest_run)
gh workflow run pages.yml --repo "$repo" --ref main
for attempt in {1..30}; do
  run=$(latest_run)
  if [[ -n "$run" && "$run" != "$before" ]]; then break; fi
  sleep 3
done
[[ -n "$run" && "$run" != "$before" ]] || { echo "No new workflow run found." >&2; exit 1; }
gh run watch "$run" --repo "$repo" --exit-status
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for attempt in {1..24}; do
  if [[ "$(curl -LsS --max-time 20 -o "$tmp/repo" -w '%{http_code}' "$url")" = 200 ]] &&
     [[ "$(curl -LsS --max-time 20 -o "$tmp/site" -w '%{http_code}' "$pages")" = 200 ]] &&
     grep -q 'PawYield Studio' "$tmp/site" &&
     curl -fsSL --max-time 20 -o "$tmp/model" "${pages}model/pawyyield_models.json" &&
     cmp -s "$tmp/model" web/model/pawyyield_models.json; then
    echo "HTTP 200 $url"
    echo "HTTP 200 $pages"
    echo "Published model matches local bytes."
    exit 0
  fi
  sleep 5
done
echo "Pages or the deployed model could not be verified." >&2
exit 1
