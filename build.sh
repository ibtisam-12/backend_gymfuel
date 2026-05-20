#!/usr/bin/env bash
# exit on error
set -o errexit

echo "=== STARTING PRODUCTION BUILD SCRIPT ==="

# 1. Install python dependencies
echo "[1/3] Installing dependencies..."
pip install -r requirements.txt

# 2. Collect static files
echo "[2/3] Collecting static files..."
python manage.py collectstatic --no-input

# 3. Pre-seed ChromaDB vector search database
echo "[3/3] Pre-seeding ChromaDB with Pakistani food prices..."
python manage.py seed_chromadb

echo "=== PRODUCTION BUILD COMPLETE ==="
