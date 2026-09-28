#!/usr/bin/env bash
#
# Rebuild the `gbm-sc` analysis environment for the GB Atlas / CD44-locus payload screen.
#
# Reproduces the environment used in Claude Science session b22443e5
# ("Brain Cancer Atlas & CAR-T Engineering Plan"): Python 3.12.14 with the
# scanpy/anndata single-cell stack plus PyDESeq2 for pseudobulk DE.
#
# Usage:
#   bash env/setup_env.sh              # exact rebuild from requirements.lock.txt (default)
#   bash env/setup_env.sh --resolve    # re-resolve newest versions from requirements.txt
#
# Notes:
#   * Uses `uv` rather than conda. The miniconda install on this machine is an
#     x86_64 build on an arm64 host ("bad CPU type in executable"), so it cannot
#     create environments; uv is native arm64.
#   * Python 3.12.14 is fetched as a uv-managed interpreter so the env does not
#     depend on whatever system python happens to be on PATH.
#
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_DIR="$REPO_ROOT/env/gbm-sc"
PY_VERSION="3.12.14"
MODE="${1:-}"

cd "$REPO_ROOT"

if ! command -v uv >/dev/null 2>&1; then
  echo "error: uv not found. Install it with:  brew install uv" >&2
  exit 1
fi

echo "==> Repo root : $REPO_ROOT"
echo "==> Env dir   : $ENV_DIR"
echo "==> Python    : $PY_VERSION"

# --- interpreter -----------------------------------------------------------
# Pin the managed build explicitly so we don't silently pick up a system 3.12.x.
PY_SPEC="cpython-${PY_VERSION}-macos-aarch64-none"
if [[ "$(uname -s)" != "Darwin" || "$(uname -m)" != "arm64" ]]; then
  PY_SPEC="$PY_VERSION"   # fall back to a plain version request off arm64 macOS
fi
uv python install "$PY_SPEC"

# --- virtual environment ---------------------------------------------------
if [[ -d "$ENV_DIR" ]]; then
  echo "==> Removing existing env"
  rm -rf "$ENV_DIR"
fi
uv venv --python "$PY_SPEC" "$ENV_DIR"

# --- packages --------------------------------------------------------------
export VIRTUAL_ENV="$ENV_DIR"
if [[ "$MODE" == "--resolve" ]]; then
  echo "==> Installing from requirements.txt (re-resolving latest)"
  uv pip install -r "$REPO_ROOT/env/requirements.txt"
  echo "==> Refreshing lockfile"
  uv pip freeze > "$REPO_ROOT/env/requirements.lock.txt"
else
  echo "==> Installing from requirements.lock.txt (exact rebuild)"
  uv pip install -r "$REPO_ROOT/env/requirements.lock.txt"
fi

# --- verify ----------------------------------------------------------------
echo "==> Verifying imports"
"$ENV_DIR/bin/python" "$REPO_ROOT/env/verify_env.py"

cat <<EOF

Environment ready.

  Activate :  source env/gbm-sc/bin/activate
  Or call  :  ./env/gbm-sc/bin/python your_script.py

EOF
