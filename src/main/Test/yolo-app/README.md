# Yolo App

## Installation

- [Install Docker Nvidia Container Kit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)

Only run first time:
```bash
python3 -m venv ./.venv
source .venv/bin/activate
pip3 install -r src/requirements.txt
```

## Commands

Run always:
```bash
source .venv/bin/activate

```

```bash
cd client
python3 client.py

cd server 
python3 server.py
```
