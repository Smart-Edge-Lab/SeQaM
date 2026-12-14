FROM python:3.12-slim-bookworm AS builder

RUN apt update -y
RUN apt install -y wget

WORKDIR /app

# Copy the requirements.txt file and install the dependencies
COPY ./api/requirements.txt .

RUN pip install --no-cache-dir --upgrade --timeout=600 -r requirements.txt

COPY api/src/edpapi_fh_dortmund_project_emulate/static /app/edpapi_fh_dortmund_project_emulate/static
COPY api/src/edpapi_fh_dortmund_project_emulate/migration/data /app/edpapi_fh_dortmund_project_emulate/static/data
COPY common/src/ModuleManagement ModuleManagement
COPY common/src/Utilities Utilities
COPY common/src/seqam_data_fh_dortmund_project_emulate/ seqam_data_fh_dortmund_project_emulate
COPY common/src/seqam_component_vocabulary_fh_dortmund_project_emulate seqam_component_vocabulary_fh_dortmund_project_emulate
COPY api/src .

ARG VERSION
ENV VERSION=$VERSION

ENV SEQAM_CONFIG_PATH=/app/Configuration
ENV SEQAM_HTTP_STATIC_ROOT=/app/edpapi_fh_dortmund_project_emulate/static

CMD ["python3", "edpapi_fh_dortmund_project_emulate/app.py"]
