import json
import os
import sys
from typing import Any

import requests
from requests import Response

EXPERIMENT_CONTEXT_HEADER = 'ExperimentContext'


def get_experiment_context(headers: dict[str, Any] | None) -> dict[str, Any] | None:
    return json.loads(
        headers.get(EXPERIMENT_CONTEXT_HEADER, '')
    ) if headers and EXPERIMENT_CONTEXT_HEADER in headers else None


def get_api_url(api_path: str) -> str:
    return f'http://{os.environ["API_HOST"]}:{os.environ["API_PORT"]}{api_path}'


def api_post(api_path: str, body: dict[str, Any]) -> Response | None:
    try:
        url = get_api_url(api_path)
        return requests.post(url, json=body)
    except Exception as err:
        sys.stderr.write(f'{err.__class__.__name__} {err}')
        return None


def api_get(api_path: str) -> Any:
    url = get_api_url(api_path)
    return requests.get(url).json()
