#!/bin/bash

cd "$(dirname "$0")" || exit $?

if [ ! -f config.sh ]
then
    echo "I create config file on base of config.example.sh"
    cp config.example.sh config.sh
fi

. config.sh

ls "$UBUNTU_SERVER_ISO" || exit $?
export UBUNTU_SERVER_ISO
ls "$UBUNTU_DESKTOP_ISO" || exit $?
export UBUNTU_DESKTOP_ISO
export PLATFORM_BIN_DISTRIB
ls "$PLATFORM_BIN_DISTRIB_PATH" || exit $?
export PLATFORM_BIN_DISTRIB_PATH
export PLATFROM_FOLDER
export SSH_USER
export ROME_DEMO_DISTRIB
ls "$ROME_DEMO_DISTRIB_PATH" || exit $?
export ROME_DEMO_DISTRIB_PATH
export ROME_DEMO_FOLDER
ls "$ROME_DEMO_SERVER_IMAGE" || exit $?
export ROME_DEMO_SERVER_IMAGE
export VM_DATA_PATH

python3 autoinstall.py "$@"
