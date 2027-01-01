#!/usr/bin/env bash
# Refresh native/www/ from the master web build (repo root = kyoto-sangyo-no-mikata/).
# MIKATA flight checklist A3: copy EVERY file index.html loads.
# Exclusions (Capacitor does not use them): sw.js, manifest.webmanifest.
# Abort if any source file is missing — never build with a silent gap.
# SRC is the parent of this native/ dir INSIDE the repo (no repo-external refs).
# Asset set verified against production on 2026-12-27:
#   index.html static refs + sw.js CORE precache + dynamic loads
#   (courses-light.js, "courses-rich-" + n + ".js" for n=1..6 per __CODE_FILE,
#    plan-meta.js). deferred-i18n.js / deferred-regplan.js are NOT loaded by
#   this web build (bridge ensure() is a no-op stub) and return 404 in
#   production, so they are intentionally not in this list.
#   firebase-config.js: added 2026-12-27 with the Sophia backend port
#   (index.html loads it before the Firebase module script).
set -euo pipefail
APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
NATIVE_DIR="$(cd "$(dirname "$0")" && pwd)"
WWW_DIR="$NATIVE_DIR/www"
SRC="$APP_DIR"
FILES=(
  index.html terms.html privacy.html splash.jpg firebase-config.js
  categories.js courses-light.js
  courses-rich-1.js
  courses-rich-2.js
  courses-rich-3.js
  courses-rich-4.js
  courses-rich-5.js
  courses-rich-6.js
  plan-meta.js
)
missing=0
for f in "${FILES[@]}"; do
  if [ ! -f "$SRC/$f" ]; then echo "MISSING: $SRC/$f" >&2; missing=1; fi
done
if [ ! -d "$SRC/icons" ]; then echo "MISSING: $SRC/icons/" >&2; missing=1; fi
if [ "$missing" -ne 0 ]; then
  echo "sync-www: source assets incomplete; aborting" >&2
  exit 1
fi
rm -rf "$WWW_DIR"
mkdir -p "$WWW_DIR/icons"
for f in "${FILES[@]}"; do cp "$SRC/$f" "$WWW_DIR/$f"; done
for i in icon-180.png icon-192.png icon-512.png icon-1024.png; do
  cp "$SRC/icons/$i" "$WWW_DIR/icons/$i"
done
echo "www/ refreshed from $SRC:"
ls "$WWW_DIR" "$WWW_DIR/icons"
md5sum "$WWW_DIR/index.html" 2>/dev/null || md5 "$WWW_DIR/index.html"
