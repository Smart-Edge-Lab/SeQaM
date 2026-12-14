#!/bin/bash

cd "$(dirname "$0")" || exit $?

. config.sh

. "$SEQAM_VENV/bin/activate"

cd ..

python3 -m mypy --install-types
python3 -m mypy --exclude 'src/(ModuleManagement|Utilities)' --strict src/ tests/
