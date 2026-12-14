#!/bin/bash

cd "$(dirname "$0")" || exit $?

cd ../../../../../api/bin/ || {
  err=$?
  pwd
  exit $err
}
. ../../src/main/Distributed/.venv/bin/activate
pip install --force-reinstall ../../common/dist/seqam_data_fh_dortmund_project_emulate-0.0.1-py3-none-any.whl
./install.sh
. config.sh
cd - || exit $?

python3 DistEventManagerModule.py
