#!/usr/bin/env bash
set -u  # treat unset variables as errors

cd "$(dirname "$0")/.." || exit 1  # go to the project root

echo "1. Backend packages"  # section title
(cd backend && source .venv/bin/activate && pip install -q pip-audit && pip-audit)  # scan python packages for known holes

echo "2. Frontend packages"  # section title
(cd frontend && npm audit --omit=dev)  # scan the node packages used in production

echo "3. Secret files in git"  # section title
git ls-files | grep -E '(^|/)\.env($|\.local)' && echo "FOUND a secret file in git" || echo "ok"  # tracked env files are a leak

echo "4. Tests"  # section title
(cd backend && source .venv/bin/activate && pytest -q)  # run the tests
