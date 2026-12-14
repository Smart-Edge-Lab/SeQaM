#!/bin/bash -x

cd "$(dirname "$0")" || exit $?

cd ..

. .venv/bin/activate

pip install --force-reinstall gunicorn==23.0.0

python3 -m mypy --exclude 'src/(ModuleManagement|Utilities)' --strict src/ tests/
