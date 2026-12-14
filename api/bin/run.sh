#!/bin/bash -x

cd "$(dirname "$0")" || exit $?

./install.sh
. config.sh
./venv.sh

cd ..

. "$SEQAM_VENV/bin/activate"

export API_HOST="localhost"

python3 src/edpapi_fh_dortmund_project_emulate/app.py
