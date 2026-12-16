#!/bin/bash
# ./scripts/install.sh
# Installs project dependencies
# all (testing, optional, and tools): ./scripts/install.sh
# specific files: ./scripts/install.sh requirements/testing.txt requirements/optional.txt

set -e

script_dir=$(dirname $0)
cd ${script_dir}/..

if [ $# -eq 0 ]; then
    set -- requirements/testing.txt requirements/optional.txt requirements/tools.txt
fi
requirements=()
for file in "$@"; do
    requirements+=(-r "$file")
done

if command -v uv >/dev/null; then
    uv pip install --python "$(python -c 'import sys; print(sys.executable)')" -U "${requirements[@]}"
else
    python -m pip install -U pip
    python -m pip install -U "${requirements[@]}"
fi
