#!/usr/bin/env bash
# Arma NEXIA_v2_prueba_windows.zip: backend del commit actual, interfaz compilada, lanzador y LEEME.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d); dest="$tmp/NEXIA_v2"; mkdir -p "$dest/frontend"
git archive HEAD backend | tar -x -C "$dest"
(cd frontend && npm ci --no-audit --no-fund >/dev/null && npx vite build >/dev/null)
cp -r frontend/dist "$dest/frontend/"
cp iniciar_nexia.py INICIAR_NEXIA.bat "$dest/"; cp distribucion/LEEME_PRUEBA_WINDOWS.txt "$dest/LEEME.txt"
(cd "$tmp" && zip -r -q NEXIA_v2_prueba_windows.zip NEXIA_v2)
mv "$tmp/NEXIA_v2_prueba_windows.zip" . && rm -rf "$tmp" && echo "NEXIA_v2_prueba_windows.zip"
