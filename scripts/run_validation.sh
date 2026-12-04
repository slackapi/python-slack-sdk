#!/bin/bash
# all: ./scripts/run_validation.sh
# single: ./scripts/run_validation.sh tests/slack_sdk_async/web/test_web_client_coverage.py

script_dir=`dirname $0`
cd ${script_dir}/..

# keep in sync with LATEST_SUPPORTED_PY in .github/workflows/ci-build.yml
LATEST_SUPPORTED_PY="3.15"
current_py=$(python --version | sed -E 's/Python ([0-9]+\.[0-9]+).*/\1/')

./scripts/install.sh

set -e

echo "Generating code ..." && python scripts/codegen.py --path .

# Run mypy type checking only on the latest supported Python version
if [[ "$current_py" == "$LATEST_SUPPORTED_PY" ]]; then
    echo "Running ruff (code formatter) ..." && ./scripts/format.sh --no-install
    echo "Running linting checks ..." && ./scripts/lint.sh --no-install
    echo "Running mypy type checking ..." && ./scripts/run_mypy.sh --no-install
else
    echo "Skipping formatting, linting, and type checking (current Python: $current_py, required: $LATEST_SUPPORTED_PY)"
fi


echo "Running tests with coverage reporting ..."
test_target="${1:-tests/}"
PYTHONPATH=$PWD:$PYTHONPATH pytest -n auto --cov-report=xml --cov=slack_sdk/ $test_target
