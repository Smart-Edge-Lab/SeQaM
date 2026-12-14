FROM python:3.12-slim-bookworm AS builder

RUN apt-get update && apt-get install -y \
    binutils

RUN pip install pyinstaller
RUN apt-get install -y iperf3

WORKDIR /build
# Copy the requirements.txt file and install the dependencies
COPY src/main/Network/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the ModuleManagement directory
COPY common/src/ModuleManagement ModuleManagement
COPY common/src/seqam_component_vocabulary_fh_dortmund_project_emulate seqam_component_vocabulary_fh_dortmund_project_emulate
COPY common/src/seqam_data_fh_dortmund_project_emulate seqam_data_fh_dortmund_project_emulate
# Copy network component
COPY src/main/Network .

ARG VERSION
ENV VERSION=$VERSION
CMD ["python3", "NetworkModules/EventManager/NetworkEventManagerModule.py"]
