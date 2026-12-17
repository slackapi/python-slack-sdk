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

if python -c 'import sys; sys.exit(sys.version_info < (3, 8))'; then
    python -m pip install -r requirements/uv.txt
    python -m uv pip install -U "${requirements[@]}"
else
    python -m pip install -U pip
    python -m pip install -U "${requirements[@]}"
fi
