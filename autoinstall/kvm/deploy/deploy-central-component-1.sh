#!/bin/bash

MY_IP_ADDRESS="$1"
PLATFROM_FOLDER="$2"

cd || exit $?
ls signoz || {
  git clone https://github.com/SigNoz/signoz.git || exit $?
}
cd signoz || exit $?
git apply ../"$PLATFROM_FOLDER"/apply-me-on-new-signoz.diff || echo "it seems like the patch is already applied"

cd || exit $?
cd "$PLATFROM_FOLDER" || exit $?
./api/bin/install.sh || exit $?
sed -i -e "s/PLEASE_CHANGE_ME/${MY_IP_ADDRESS}/g" ~/.seqam_fh_dortmund_project_emulate/env || exit $?
cd bare-composes || exit $?
./generate-docker-composes.sh || exit $?
