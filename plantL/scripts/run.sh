#!/usr/bin/env bash
set -euo pipefail

ADDON_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_DIR="$(dirname "$ADDON_DIR")"
BLENDER="${BLENDER:-blender}"
DIST_DIR="${PLANTL_DIST:-$REPO_DIR/dist}"
VERSION="$(sed -n 's/^version = "\(.*\)"/\1/p' "$ADDON_DIR/blender_manifest.toml")"
cd "$REPO_DIR"

case "${1:-help}" in
  test)
    python3 -m unittest discover -s plantL/tests -t .
    "$BLENDER" -b --factory-startup --python-exit-code 1 --python plantL/tests/blender_smoke.py
    ;;
  build)
    mkdir -p "$DIST_DIR"
    "$BLENDER" --factory-startup --command extension build --source-dir plantL --output-dir "$DIST_DIR"
    ;;
  install)
    BUILD_DIR="$(mktemp -d)"
    trap 'rm -rf "$BUILD_DIR"' EXIT
    "$BLENDER" --factory-startup --command extension build --source-dir plantL --output-dir "$BUILD_DIR"
    "$BLENDER" -b --command extension install-file -r user_default -e "$BUILD_DIR/plantl-$VERSION.zip"
    ;;
  *)
    echo "usage: plantL/scripts/run.sh {test|build|install}"
    ;;
esac
