#!/bin/bash

cd "$(dirname "$0")"

../../api/bin/venv.sh

. ../../api/bin/config.sh

. "$SEQAM_VENV/bin/activate"

cd ../main/Central || exit $?

pip install -r ../../../api/requirements-test.txt || exit $?
pip install -r ../../../src/main/Network/seqam-net-spy/requirements.txt || exit $?
pip install -r ../../../src/main/Distributed/requirements.txt || exit $?
