import os
import sys

import queue
import logging


# Configure logging
logging.basicConfig(level=logging.ERROR)

ROOT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ROOT_PATH = ROOT_PATH.split("Modules")[0]
sys.path.append(ROOT_PATH)

from ModuleManagement.DataModels.event import StressEvent
from ModuleManagement.DataModels.StressEvent import construct_stress_event
from ModuleManagement.stress_utils import apply_stress


def handle_stress_event(stress_event: StressEvent) -> list[str]:
    try:
        try:
            return apply_stress(stress_event, construct_stress_event, do_shlex=True)
        except Exception as e:
            logging.error(f"Error handling event: {e}")
            return []
    except ValueError as e:
        logging.error(f"Error handling event: {e}")
        return []
    except Exception as e:
        logging.error(f"Error handling event: {e}")
        return []
