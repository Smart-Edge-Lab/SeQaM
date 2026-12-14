#!/bin/bash

cd "$(dirname "$0")" || exit $?

. config.sh

./venv.sh || exit $?

cd ..

./bin/mypy.sh || exit $?

pwd

. "$SEQAM_VENV/bin/activate"

pytest
