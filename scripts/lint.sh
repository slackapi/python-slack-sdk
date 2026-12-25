
#!/bin/bash
# ./scripts/lint.sh

script_dir=`dirname $0`
cd ${script_dir}/..

if [[ "$1" != "--no-install" ]]; then
    ./scripts/install.sh requirements/tools.txt
fi

ruff format --check slack/ slack_sdk/ tests/ integration_tests/
ruff check slack/ slack_sdk/
