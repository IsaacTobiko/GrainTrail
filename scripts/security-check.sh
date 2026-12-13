#!/usr/bin/env bash
set -u

cd "$(dirname "$0")/.." || exit 1

echo "1. Backend packages"
(cd backend && source .venv/bin/activate && pip install -q pip-audit && pip-audit)

echo "2. Frontend packages"
(cd frontend && npm audit --omit=dev)

echo "3. Secret files in git"
git ls-files | grep -E '(^|/)\.env($|\.local)' && echo "FOUND a secret file in git" || echo "ok"

echo "4. Secret values in code"
git grep -n -I -E "(SECRET_KEY|PASSWORD|API_KEY|TOKEN)[A-Z_]*[ ]*[:=][ ]*['\"]?[A-Za-z0-9+/_-]{8,}|://[A-Za-z0-9_]+:[^@$ ]{3,}@" -- . ':!*.md' ':!*.lock' ':!package-lock.json' ':!*.example' ':!*alembic.ini' ':!scripts/security-check.sh' ':!backend/tests' && echo "FOUND a possible secret" || echo "ok"

echo "XSS sinks in the frontend"
grep -rn -E "dangerouslySetInnerHTML|innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(" frontend/src && echo "FOUND an unsafe pattern" || echo "ok"

echo "5. Tests"
(cd backend && source .venv/bin/activate && pytest -q)
