#!/bin/bash

cd "$(dirname "$0")" || exit $?

# sudo apt-get update && apt-get install -y \
#    binutils || exit $?

python3 -m venv ~/venv.net-spy || {
	err=$?
	echo error in venv
	exit $err
}

. ~/venv.net-spy/bin/activate

pip install --no-cache-dir -r requirements.txt || {
        err=$?
        echo error in pip install
        exit $err
}

sudo apt-get install -y wireshark-common \
  tcpdump \
  tshark || {
        err=$?
        echo error in apt-get
        exit $err
}

if [ ! -f config.sh ]
then
    echo "I create config file on base of config.example.sh"
    cp config.example.sh config.sh
fi

. config.sh

export API_HOST
export API_PORT
export SEQAM_NET_SPY_NIC
export SEQAM_NET_SPY_IP_DST
export SEQAM_NET_SPY_IP_SRC
export SEQAM_NET_SPY_NAME
export SEQAM_NET_SPY_MOCK
export SEQAM_NET_SPY_AS_SERVICE

python3 src/seqam_net_spy_fh_dortmund_project_emulate/dataCollector.py

