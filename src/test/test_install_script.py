"""Tests for api/bin/install.sh (issue #123: ModuleConfig.json is retired)."""
import os
import subprocess
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..'))
INSTALL_SCRIPT = os.path.join(ROOT, 'api', 'bin', 'install.sh')
SOURCE_CONFIG = os.path.join(ROOT, 'src', 'main', 'Central', 'Configuration')
CONFIG_DIR_NAME = '.seqam_fh_dortmund_project_emulate'


class InstallScriptTest(unittest.TestCase):
    def setUp(self) -> None:
        self.home = tempfile.TemporaryDirectory()
        self.config_path = os.path.join(self.home.name, CONFIG_DIR_NAME)

    def tearDown(self) -> None:
        self.home.cleanup()

    def _install(self) -> subprocess.CompletedProcess:
        env = dict(os.environ, HOME=self.home.name)
        return subprocess.run(['bash', INSTALL_SCRIPT], env=env, capture_output=True, text=True, check=True)

    def test_module_config_json_is_not_shipped(self) -> None:
        self.assertFalse(os.path.exists(os.path.join(SOURCE_CONFIG, 'ModuleConfig.json')))

    def test_install_script_does_not_check_module_config_json(self) -> None:
        with open(INSTALL_SCRIPT, encoding='utf-8') as f:
            self.assertNotIn('ModuleConfig.json', f.read())

    def test_fresh_install_copies_configuration_and_generates_key(self) -> None:
        self._install()
        for name in ('env', 'ScenarioConfig.json', 'ExperimentConfig.json', 'RouterConfig.json', 'ecdsa', 'ecdsa.pub'):
            self.assertTrue(os.path.isfile(os.path.join(self.config_path, name)), name)
        self.assertFalse(os.path.exists(os.path.join(self.config_path, 'ModuleConfig.json')))

    def test_reinstall_keeps_existing_files_and_adds_missing_ones(self) -> None:
        os.makedirs(self.config_path)
        scenario = os.path.join(self.config_path, 'ScenarioConfig.json')
        with open(scenario, 'w', encoding='utf-8') as f:
            f.write('{"edited": "by user"}')

        self._install()

        with open(scenario, encoding='utf-8') as f:
            self.assertEqual(f.read(), '{"edited": "by user"}')
        self.assertTrue(os.path.isfile(os.path.join(self.config_path, 'ExperimentConfig.json')))

    def test_reinstall_keeps_existing_key(self) -> None:
        self._install()
        with open(os.path.join(self.config_path, 'ecdsa'), encoding='utf-8') as f:
            key = f.read()
        self._install()
        with open(os.path.join(self.config_path, 'ecdsa'), encoding='utf-8') as f:
            self.assertEqual(f.read(), key)


if __name__ == '__main__':
    unittest.main()
