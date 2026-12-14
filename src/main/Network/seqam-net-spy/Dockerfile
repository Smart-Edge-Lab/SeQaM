FROM python:3.12-slim-bookworm AS builder

RUN apt-get update && apt-get install -y \
    binutils

RUN pip install pyinstaller

RUN apt-get install -y wireshark-common
RUN apt-get install -y tcpdump
RUN apt-get install -y tshark
WORKDIR /app
# Copy the requirements.txt file and install the dependencies
COPY src/main/Network/seqam-net-spy/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy netspy component
COPY src/main/Network/seqam-net-spy/src .
COPY common/src/seqam_component_vocabulary_fh_dortmund_project_emulate ./seqam_component_vocabulary_fh_dortmund_project_emulate
COPY common/src/seqam_data_fh_dortmund_project_emulate ./seqam_data_fh_dortmund_project_emulate
COPY common/src/ModuleManagement ModuleManagement

COPY src/main/Network/seqam-net-spy/src/seqam_net_spy_fh_dortmund_project_emulate/*.sh .

ARG VERSION
ENV VERSION=$VERSION
CMD ["python3", "seqam_net_spy_fh_dortmund_project_emulate/dataCollector.py"]
