#!/usr/bin/env bash
# Publish a private, version-scoped scoring bundle or retrieve one on EC2.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${BUCKET:?Set BUCKET to a private S3 bucket name}"
: "${VERSION:?Set VERSION to the 12-character model version}"
[[ "$VERSION" =~ ^[a-f0-9]{12}$ ]] || exit 2
prefix="s3://$BUCKET/fraudguard/$VERSION"
case "${1:-}" in
  upload)
    python -c 'import json,os; assert json.load(open("artifacts/metrics.json"))["version"]==os.environ["VERSION"]'
    aws s3 cp artifacts/ "$prefix/" --recursive --exclude '*' --include '*.joblib' --include 'metrics.json' --sse AES256 --no-follow-symlinks
    ;;
  download)
    mkdir -p artifacts
    if [ -f artifacts/metrics.json ]; then echo "Use a new release directory to preserve the current model"; exit 1; fi
    aws s3 cp "$prefix/" artifacts/ --recursive --exclude '*' --include '*.joblib' --include 'metrics.json'
    python -c 'import json,os,pathlib; d=json.load(open("artifacts/metrics.json")); assert d["version"]==os.environ["VERSION"] and all(pathlib.Path("artifacts", n+".joblib").is_file() for n in d["models"])'
    ;;
  *) echo 'Use upload or download'; exit 2;;
esac
