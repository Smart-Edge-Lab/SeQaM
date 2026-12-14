FROM python:3.12-slim-bookworm

RUN apt-get update && apt-get install -y \
    gettext-base

WORKDIR /app

COPY common/requirements.txt .

RUN pip install --no-cache-dir --upgrade -r requirements.txt

COPY common/src/ModuleManagement ModuleManagement
COPY common/src/Utilities Utilities
COPY common/src/seqam_data_fh_dortmund_project_emulate seqam_data_fh_dortmund_project_emulate
COPY common/src/seqam_component_vocabulary_fh_dortmund_project_emulate seqam_component_vocabulary_fh_dortmund_project_emulate
COPY bare-composes/src/docker_compose_tree_generator docker_compose_tree_generator

ARG VERSION
ENV VERSION=$VERSION

ENTRYPOINT ["python3", "docker_compose_tree_generator/generate_docker_compose_tree.py"]
