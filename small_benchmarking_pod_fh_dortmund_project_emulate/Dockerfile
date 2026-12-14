FROM python:3.12-slim-bookworm

RUN apt-get update && apt-get install -y \
    stress-ng

WORKDIR /app

COPY small_benchmarking_pod_fh_dortmund_project_emulate/requirements.txt .

RUN pip install --no-cache-dir --upgrade -r requirements.txt

COPY common/src/ModuleManagement ModuleManagement
COPY common/src/seqam_component_vocabulary_fh_dortmund_project_emulate seqam_component_vocabulary_fh_dortmund_project_emulate
COPY common/src/seqam_data_fh_dortmund_project_emulate seqam_data_fh_dortmund_project_emulate
COPY small_benchmarking_client_fh_dortmund_project_emulate/src/benchmark_common_fh_dortmund_project_emulate benchmark_common_fh_dortmund_project_emulate
COPY small_benchmarking_pod_fh_dortmund_project_emulate/src/small_benchmarking_pod_fh_dortmund_project_emulate small_benchmarking_pod_fh_dortmund_project_emulate

ARG VERSION
ENV VERSION=$VERSION
ENTRYPOINT ["python3", "small_benchmarking_pod_fh_dortmund_project_emulate/app.py"]
