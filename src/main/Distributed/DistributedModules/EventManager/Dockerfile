FROM python:3.12-slim-bookworm AS builder

RUN apt-get update && apt-get install -y \
    binutils

RUN pip install pyinstaller

RUN apt-get install -y \
    gcc \
    python3-dev \
    build-essential \
    linux-headers-generic \
    && rm -rf /var/lib/apt/lists/*

RUN apt-get update && apt-get install -y \
    stress-ng \
    && rm -rf /var/lib/apt/lists/* \

WORKDIR /build
# Copy the requirements.txt file and install the dependencies
COPY src/main/Distributed/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common/src/ModuleManagement ModuleManagement
COPY common/src/seqam_component_vocabulary_fh_dortmund_project_emulate seqam_component_vocabulary_fh_dortmund_project_emulate
COPY common/src/seqam_data_fh_dortmund_project_emulate seqam_data_fh_dortmund_project_emulate
# Copy ModuleManagement and source code directories
COPY src/main/Distributed .

ARG VERSION
ENV VERSION=$VERSION
CMD ["python3", "DistributedModules/EventManager/DistEventManagerModule.py"]
