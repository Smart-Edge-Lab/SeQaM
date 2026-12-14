#!/bin/bash

cd "$(dirname "$0")"

. install.config.sh

cd ../..

echo Installing configuration on $SEQAM_CONFIG_PATH
mkdir -p "$SEQAM_CONFIG_PATH"
# -n: never overwrite configuration files the user already has
cp -n src/main/Central/Configuration/* "$SEQAM_CONFIG_PATH"

OPENSSH_PRIVATE_KEY="$SEQAM_CONFIG_PATH/ecdsa"

if [ -f $OPENSSH_PRIVATE_KEY ]
then
  echo Key $OPENSSH_PRIVATE_KEY already exists
else
  ssh-keygen -q -t ecdsa -N '' -f $OPENSSH_PRIVATE_KEY <<<y >/dev/null 2>&1
  chmod 600 $OPENSSH_PRIVATE_KEY
  echo OpenSsh key pair was generated
fi
