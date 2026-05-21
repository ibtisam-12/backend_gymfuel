#!/usr/bin/env bash
# exit on error
set -o errexit

echo "=== STARTING PRODUCTION BUILD SCRIPT ==="

# 1. Install python dependencies
echo "[1/4] Installing dependencies..."
pip install -r requirements.txt

# 2. Apply database migrations
echo "[2/4] Applying database migrations..."
python manage.py migrate --no-input

# 3. Collect static files
echo "[3/4] Collecting static files..."
python manage.py collectstatic --no-input

# 4. Optionally pre-seed ChromaDB vector search database
if [ "$SEED_CHROMADB_ON_BUILD" = "true" ]; then
  echo "[4/4] Pre-seeding ChromaDB with Pakistani food prices..."
  python manage.py seed_chromadb
else
  echo "[4/4] Skipping ChromaDB seed. Set SEED_CHROMADB_ON_BUILD=true to enable it."
fi

echo "=== PRODUCTION BUILD COMPLETE ==="
