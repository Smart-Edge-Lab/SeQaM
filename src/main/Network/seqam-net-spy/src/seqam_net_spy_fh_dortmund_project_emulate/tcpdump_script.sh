#!/bin/bash
tcpdump -ni "$SEQAM_NET_SPY_NIC" -w dump.pcap &

