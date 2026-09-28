#!/usr/bin/env bash
#
# Create the private GitHub repository for this project and push the code layer.
#
# Prerequisite (one interactive step, run it yourself first):
#     gh auth login
#
# Then:
#     bash env/push_github.sh                 # repo name defaults to gb-atlas
#     bash env/push_github.sh my-repo-name
#
# What gets pushed: code/, docs/, env/, logs/, data/MANIFEST.csv, README.md and
# the session export -- about 4.7 MB across 44 files.
#
# What does NOT get pushed: raw/, clean/ and atlas/ (~54 G of h5ad payloads) and
# the env/gbm-sc/ virtualenv. Those are git-ignored by design; the data is
# identified by SHA-256 and accession in data/MANIFEST.csv instead.
#
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_NAME="${1:-gb-atlas}"

cd "$REPO_ROOT"

if ! command -v gh >/dev/null 2>&1; then
  echo "error: gh not found.  brew install gh" >&2
  exit 1
fi

if ! gh auth status >/dev/null 2>&1; then
  cat >&2 <<'EOF'
error: not logged in to GitHub.

Run this yourself first (it opens a browser, so it cannot be automated here):

    gh auth login

Choose: GitHub.com -> HTTPS -> authenticate in browser.
Then re-run this script.
EOF
  exit 1
fi

ACCOUNT="$(gh api user --jq .login)"
echo "==> Authenticated as : $ACCOUNT"
echo "==> Repository       : $ACCOUNT/$REPO_NAME (private)"

# Refuse to push a dirty tree -- otherwise what lands on the remote is not what
# the last commit says it is.
if [[ -n "$(git status --porcelain)" ]]; then
  echo "error: working tree is dirty. Commit or stash first:" >&2
  git status --short >&2
  exit 1
fi

echo
echo "==> These files will be published:"
git ls-files | sed 's/^/      /'
TRACKED_SIZE="$(git ls-files -z | xargs -0 du -ch 2>/dev/null | tail -1 | cut -f1)"
echo "    ($(git ls-files | wc -l | tr -d ' ') files, ${TRACKED_SIZE})"
echo
read -r -p "Create private repo and push? [y/N] " reply
[[ "$reply" == "y" || "$reply" == "Y" ]] || { echo "aborted"; exit 1; }

if gh repo view "$ACCOUNT/$REPO_NAME" >/dev/null 2>&1; then
  echo "==> Repo already exists; adding it as a remote"
  git remote get-url origin >/dev/null 2>&1 \
    || git remote add origin "https://github.com/$ACCOUNT/$REPO_NAME.git"
  git push -u origin main
else
  gh repo create "$REPO_NAME" \
    --private \
    --source=. \
    --remote=origin \
    --push \
    --description "Pan-brain-cancer CD44-locus payload screen: environment, recovered pipeline, and data manifest"
fi

echo
echo "Done: $(gh repo view "$ACCOUNT/$REPO_NAME" --json url --jq .url)"
