import unittest

from ModuleManagement.DataModels.event import HelpEvent
from edpapi_fh_dortmund_project_emulate.event.event_service import get_help_text


class EventServiceTest(unittest.TestCase):
    def test_get_help_text(self) -> None:
        self.assertEqual(
            'start_module [comment:str] [module:experiment_dispatcher|sap] [source:file|cache]',
            get_help_text(HelpEvent(action='help', command='start_module'))
        )
