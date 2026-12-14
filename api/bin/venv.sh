#!/bin/bash

cd "$(dirname "$0")" || exit $?

. config.sh

cd ..

python3 -m venv "$SEQAM_VENV" || exit $?

. "$SEQAM_VENV/bin/activate"

pip install -r requirements.txt || exit $?
pip install -r requirements-test.txt || exit $?
