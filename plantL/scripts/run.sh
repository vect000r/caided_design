#!/usr/bin/env bash
set -euo pipefail

ADDON_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_DIR="$(dirname "$ADDON_DIR")"
BLENDER="${BLENDER:-blender}"
cd "$REPO_DIR"

case "${1:-help}" in
  test)
    python3 -m unittest discover -s plantL/tests -t .
    "$BLENDER" -b --factory-startup --python-exit-code 1 --python plantL/tests/blender_smoke.py
    ;;
  render)
    shift
    "$BLENDER" -b --factory-startup --python-exit-code 1 --python plantL/scripts/render_previews.py -- "$@"
    ;;
  demo)
    "$BLENDER" -b --factory-startup --python-exit-code 1 --python plantL/scripts/build_demo.py
    ;;
  open)
    [ -f plantL/docs/demo.blend ] || "$0" demo
    "$BLENDER" plantL/docs/demo.blend --python plantL/scripts/open_demo.py
    ;;
  build)
    mkdir -p plantL/dist
    "$BLENDER" --factory-startup --command extension build --source-dir plantL --output-dir plantL/dist
    ;;
  install)
    "$0" build
    "$BLENDER" -b --command extension install-file -r user_default -e "plantL/dist/plantl-$(sed -n 's/^version = "\(.*\)"/\1/p' plantL/blender_manifest.toml).zip"
    ;;
  report)
    python3 plantL/scripts/build_report.py
    ;;
  *)
    echo "usage: plantL/scripts/run.sh {test|render [args]|demo|open|build|install|report}"
    ;;
esac
