#!/bin/bash
set -euo pipefail

npx changeset version
npm install --package-lock-only
version=$(jq -r .version package.json)
sed -i.bak "s/^__version__ = .*/__version__ = \"${version}\"/" slack_sdk/version.py
rm slack_sdk/version.py.bak
if [ -n "${API_REFERENCE:-}" ]; then
  rm -rf docs/reference
  cp -R "${API_REFERENCE}" docs/reference
else
  ./scripts/generate_api_docs.sh
fi
