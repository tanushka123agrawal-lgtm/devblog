#!/usr/bin/env bash
set -euo pipefail
bucket=${1:?Usage: deploy/upload-assets.sh S3_BUCKET}
cd "$(dirname "$0")/../public"
put() {
  aws s3api put-object --bucket "$bucket" --key "$1" --body "$1" \
    --cache-control 'public, max-age=300' --content-type "$2" >/dev/null
}
put index.html 'text/html; charset=utf-8'
put styles.css 'text/css; charset=utf-8'
put app.js 'text/javascript; charset=utf-8'
put articles.js 'text/javascript; charset=utf-8'
echo 'DevBlog frontend assets uploaded.'
