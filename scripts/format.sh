#!/bin/bash
# ./scripts/format.sh

script_dir=`dirname $0`
cd ${script_dir}/..

if [[ "$1" != "--no-install" ]]; then
    ./scripts/install.sh requirements/tools.txt
fi

ruff check --fix slack/ slack_sdk/
ruff format slack/ slack_sdk/ tests/ integration_tests/
