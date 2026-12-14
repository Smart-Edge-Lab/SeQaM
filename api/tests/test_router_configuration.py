import unittest

from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import _process_router_config

ORIGINAL_CONFIG = {
    "common": {
        "a": 1,
        "b": 2,
        "some": {
            "x": "x",
            "y": "y"
        }
    },
    "foo": {
        "extends": "common",
        "c": 3,
        "some": {
            "z": "z"
        }
    },
    "bar": {
        "extends": "common",
        "d": 4
    },
    "baz": {
        "extends": "foo",
        "a": 10,
        "e": 5
    }
}


EXPECTED_PROCESSED_CONFIG = {
    "common": {
        "a": 1,
        "b": 2,
        "some": {
            "x": "x",
            "y": "y"
        }
    },
    "foo": {
        "extends": "common",
        "a": 1,
        "b": 2,
        "c": 3,
        "some": {
            "x": "x",
            "y": "y",
            "z": "z"
        }
    },
    "bar": {
        "extends": "common",
        "a": 1,
        "b": 2,
        "d": 4,
        "some": {
            "x": "x",
            "y": "y"
        }
    },
    "baz": {
        "extends": "foo",
        "a": 10,
        "b": 2,
        "c": 3,
        "e": 5,
        "some": {
            "x": "x",
            "y": "y",
            "z": "z"
        }
    },
}


class RouterConfigurationTest(unittest.TestCase):
    def test_process_router_config(self) -> None:
        actual_processed_config = _process_router_config(ORIGINAL_CONFIG)
        self.assertEqual(
            EXPECTED_PROCESSED_CONFIG,
            actual_processed_config
        )
