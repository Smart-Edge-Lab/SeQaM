#!/bin/bash -x

cd "$(dirname "$0")" || exit $?

cd ..

. .venv/bin/activate

python3 --version

python3 -c "import gunicorn; print(gunicorn.__path__)"
