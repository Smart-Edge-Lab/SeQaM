"""Consistency checks for seqam-specification.md (issue #123)."""
import ast
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..'))
SPEC_PATH = os.path.join(ROOT, 'seqam-specification.md')


EVENT_PY = os.path.join(ROOT, 'common', 'src', 'ModuleManagement', 'DataModels', 'event.py')


def _event_actions_and_fields() -> dict[str, list[str]]:
    """action -> user-visible fields, read from EventFactory without importing pydantic."""
    with open(EVENT_PY, encoding='utf-8') as f:
        tree = ast.parse(f.read())
    classes: dict[str, tuple[list[str], list[str]]] = {}
    actions: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            fields = [n.target.id for n in node.body
                      if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)]
            classes[node.name] = ([b.id for b in node.bases if isinstance(b, ast.Name)], fields)
            if node.name == 'EventFactory':
                for n in node.body:
                    if isinstance(n, ast.AnnAssign) and isinstance(n.value, ast.Dict):
                        for k, v in zip(n.value.keys, n.value.values):
                            actions[k.value] = v.id

    def all_fields(name: str) -> list[str]:
        if name not in classes:
            return []
        bases, fields = classes[name]
        res: list[str] = []
        for b in bases:
            res.extend(all_fields(b))
        return res + fields

    hidden = ('action', 'experiment_context', 'comment')
    return {
        action: sorted({f for f in all_fields(cls) if f not in hidden and not f.startswith('hidden_')})
        for action, cls in actions.items()
    }


def _read_spec() -> str:
    with open(SPEC_PATH, encoding='utf-8') as f:
        return f.read()


def _without_code_blocks(text: str) -> str:
    return re.sub(r'```.*?```', '', text, flags=re.S)


def _slug(heading: str) -> str:
    """GitHub/GitLab-style heading anchor."""
    slug = heading.strip().lower()
    slug = re.sub(r'[^\w\- ]', '', slug)
    return slug.replace(' ', '-')


class SpecificationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.spec = _read_spec()
        self.prose = _without_code_blocks(self.spec)

    def test_internal_links_resolve(self) -> None:
        anchors = {_slug(h) for h in re.findall(r'^#+ (.*)$', self.prose, flags=re.M)}
        links = set(re.findall(r'\]\(#([^)]*)\)', self.prose))
        self.assertEqual(sorted(links - anchors), [])

    def test_no_empty_links(self) -> None:
        self.assertNotIn(']()', self.prose)

    def test_no_deleted_central_modules(self) -> None:
        self.assertNotIn('src/main/Central/Modules', self.spec)

    def test_module_config_json_is_retired(self) -> None:
        self.assertNotIn('ModuleConfig.json', self.spec)
        self.assertNotIn('ExperimentContext', self.spec)

    def test_architecture_paths_exist(self) -> None:
        architecture = self.spec.split('## Architecture', 1)[1].split('\n## ', 1)[0]
        paths = re.findall(r'@([\w./-]+)', architecture)
        self.assertTrue(paths)
        missing = [p for p in paths if not os.path.exists(os.path.join(ROOT, p))]
        self.assertEqual(missing, [])

    def test_optimal_worker_node_documents_all_weights(self) -> None:
        with open(os.path.join(ROOT, 'api', 'src', 'edpapi_fh_dortmund_project_emulate', 'app.py'), encoding='utf-8') as f:
            app = f.read()
        signature = app.split('async def get_optimal_worker_node(', 1)[1].split(')', 1)[0]
        weights = re.findall(r'(\w+_weight)\s*:', signature)
        self.assertIn('cpu_load_weight', weights)
        section = self.spec.split('#### Get Optimal Worker Node', 1)[1].split('\n---', 1)[0]
        missing = [w for w in weights if f'| {w} ' not in section]
        self.assertEqual(missing, [])

    def test_cost_function_has_cpu_terms(self) -> None:
        section = self.spec.split('#### Cost Function', 1)[1].split('\n#### ', 1)[0]
        self.assertIn('w_{load}', section)
        self.assertIn('w_{pressure}', section)


    def _command_sections(self) -> list[str]:
        chapter = self.spec.split('\n## 2. Event Orchestrator', 1)[1].split('\n## 3. ', 1)[0]
        return chapter.split('\n### ')

    def test_every_command_is_documented_with_its_fields(self) -> None:
        sections = self._command_sections()
        problems = []
        for action, fields in _event_actions_and_fields().items():
            matching = [sec for sec in sections if f'\n**{action}**' in sec]
            if not matching:
                problems.append(f'{action}: no synopsis')
                continue
            missing = [f for f in fields if f'**{f}**' not in matching[0]]
            if missing:
                problems.append(f'{action}: missing {missing}')
        self.assertEqual(problems, [])

    def test_comment_argument_is_documented(self) -> None:
        requirements = [s for s in self._command_sections() if s.startswith('Event Orchestrator functional requirements')]
        self.assertIn('**comment**', requirements[0])

    def _api_sections(self) -> list[str]:
        chapter = self.spec.split('\n## 8. API', 1)[1].split('\n## 9. ', 1)[0]
        return chapter.split('\n#### ')

    def _api_rows(self, section: str) -> set[tuple[str, str]]:
        return set(re.findall(r'^\|\s*(GET|POST|PUT|DELETE|WebSocket)\s*\|\s*(\S+)\s*\|', section, flags=re.M))

    def test_every_api_route_is_documented(self) -> None:
        documented: set[tuple[str, str]] = set()
        for section in self._api_sections():
            documented |= self._api_rows(section)
        missing = [f'{m} {p}' for m, p, _, _ in _api_routes() if (m, p) not in documented]
        self.assertEqual(missing, [])

    def test_every_api_parameter_is_documented(self) -> None:
        sections = self._api_sections()
        problems = []
        for method, path, params, _ in _api_routes():
            matching = [s for s in sections if (method, path) in self._api_rows(s)]
            if not matching:
                continue  # reported by test_every_api_route_is_documented
            missing = [p for p in params if f'| {p} ' not in matching[0]]
            if missing:
                problems.append(f'{method} {path}: {missing}')
        self.assertEqual(problems, [])

    def test_deprecated_routes_are_marked(self) -> None:
        for method, path, _, deprecated in _api_routes():
            if not deprecated:
                continue
            section = [s for s in self._api_sections() if (method, path) in self._api_rows(s)][0]
            row = [line for line in section.splitlines() if re.match(rf'^\|\s*{method}\s*\|\s*{re.escape(path)}\s*\|', line)][0]
            self.assertIn('deprecated', row.lower(), path)

    def test_router_emulator_config_matches_model(self) -> None:
        section = self.spec.split('#### Manage Router Emulator Config', 1)[1].split('\n---', 1)[0]
        self.assertNotIn('delay', section)
        for field in ('bytes_sent_per_second', 'bytes_recv_per_second', 'bandwidth'):
            self.assertIn(f'| {field} ', section)

    def test_service_probabilities_returns_benchmark_scores(self) -> None:
        section = self.spec.split('#### Get Service Probabilities', 1)[1].split('\n---', 1)[0]
        self.assertIn('BenchmarkScores', section)
        self.assertNotIn('dictionary mapping worker node names to their selection probability', section)


    # every ComponentType and every passive device type the API spies on has a component chapter
    COMPONENT_CHAPTERS = {
        'chat': 'Web Frontend Console',
        'distributed_event_manager': 'Distributed Event Manager Agent',
        'network_event_manager': 'Network Event Manager Agent',
        'net_spy': 'Net Spy',
        'benchmark_agent': 'Small Benchmarking Pod',
        'benchmark_client': 'Small Benchmarking Client',
        'local_resource_fetcher': 'Local Resource Fetcher',
        '5g_ue': '5G Spy',
        'wifi_ue': 'WiFi Spy',
        'mqtt_broker': 'MQTT Spy',
        'router': 'Router Emulator',
    }

    def test_every_component_has_a_chapter(self) -> None:
        hello_py = os.path.join(ROOT, 'common', 'src', 'seqam_component_vocabulary_fh_dortmund_project_emulate', 'hello.py')
        with open(hello_py, encoding='utf-8') as f:
            component_types = re.findall(r"^\s+(\w+) = '\w+'", f.read(), flags=re.M)
        self.assertIn('local_resource_fetcher', component_types)
        self.assertEqual(sorted(set(component_types) - set(self.COMPONENT_CHAPTERS)), [])
        chapters = re.findall(r'^## \d+\. (.*)$', self.spec, flags=re.M)
        missing = [name for name in self.COMPONENT_CHAPTERS.values() if name not in chapters]
        self.assertEqual(missing, [])

    def test_architecture_lists_every_chapter(self) -> None:
        architecture = self.spec.split('## Architecture', 1)[1].split('\n### ', 1)[0]
        chapters = re.findall(r'^## (\d+)\. (.*)$', self.spec, flags=re.M)
        missing = [f'{n}. {name}' for n, name in chapters if f'[**{name}**](#{_slug(n + ". " + name)})' not in architecture]
        self.assertEqual(missing, [])

    def _chapter(self, title: str) -> str:
        """Text of the chapter headed '# title' or '## title', up to the next heading of the same or a higher level."""
        heading = re.search(rf'^(#{{1,2}}) {re.escape(title)}$', self.spec, flags=re.M)
        self.assertIsNotNone(heading, title)
        rest = self.spec[heading.end():]
        end = re.search(rf'^#{{1,{len(heading.group(1))}}} ', rest, flags=re.M)
        return rest[:end.start()] if end else rest

    def test_agent_routes_are_documented(self) -> None:
        constants_py = os.path.join(ROOT, 'common', 'src', 'ModuleManagement', 'Constants.py')
        with open(constants_py, encoding='utf-8') as f:
            classes = {
                name: dict(re.findall(r'^\s+(\w+_ROUTE) = "([^"]+)"', body, flags=re.M))
                for name, body in re.findall(r'^class (\w+)\(?[^\n]*\n((?:[ \t]+[^\n]*\n|\n)*)', f.read(), flags=re.M)
            }
        common = classes['CommonEventConstants']
        for cls, chapter in (('DistrInfrastructureEventConstants', '5. Distributed Event Manager Agent'),
                             ('DistrNetworkEventConstants', '6. Network Event Manager Agent')):
            text = self._chapter(chapter)
            routes = {**common, **classes[cls]}.values()
            self.assertEqual([r for r in routes if f'| {r} ' not in text], [], chapter)

    def test_cpu_stress_mechanism_matches_stress_ng(self) -> None:
        text = self._chapter('5. Distributed Event Manager Agent')
        self.assertIn('stress-ng', text)
        self.assertNotIn('add only the lacking', text)

    def test_known_code_bugs_are_linked(self) -> None:
        # Class C findings of plans/123.md stay normative in the spec, with their ticket next to them.
        for chapter, tickets in (('5. Distributed Event Manager Agent', ('#130',)),
                                 ('6. Network Event Manager Agent', ('#131', '#133', '#139')),
                                 ('Score calculation for selecting server using benchmark latency and system metrics', ('#128',))):
            text = self._chapter(chapter)
            self.assertEqual([t for t in tickets if t not in text], [], chapter)
        self.assertIn('#129', self.spec.split('### Benchmark Service', 1)[1].split('\n## ', 1)[0])

    def test_agentless_manager_documents_reference_deployment(self) -> None:
        with open(os.path.join(ROOT, 'src', 'main', 'agent-less', 'docker-compose.yaml'), encoding='utf-8') as f:
            compose = f.read()
        port = re.search(r'- (\d+):\d+', compose).group(1)
        user = re.search(r'USER_NAME=(\w+)', compose).group(1)
        text = self._chapter('7. Agentless (ssh) Manager')
        self.assertIn(f'**{port}**', text)
        self.assertIn(f'**{user}**', text)

    def test_cluster_score_is_normalized(self) -> None:
        text = self._chapter('Score calculation for selecting server using benchmark latency and system metrics')
        self.assertRegex(text, r'cluster\\_metrics\\_score_m = \\frac')

    def test_deployment_chapter_covers_packaging(self) -> None:
        text = self._chapter('Deployment and Packaging')
        templates = sorted(f for f in os.listdir(os.path.join(ROOT, 'bare-composes', 'templates')) if 'template' in f)
        expected = templates + ['generate-docker-composes.sh', 'docker_compose_tree_generator', 'autoinstall/kvm',
                                'deploy-central-cluster.md', 'deploy-side-cluster.md', 'SPAN_SERVICE_TYPE']
        self.assertEqual([e for e in expected if e not in text], [])

    def test_one_step_installer_is_documented(self) -> None:
        text = self._chapter('Deployment and Packaging')
        for item in ('install.sh', 'INSTALL.md', 'SigNoz Foundry', 'cloud-vms.sh', 'fast-build.sh --local'):
            self.assertIn(item, text)
        self.assertTrue(os.path.isfile(os.path.join(ROOT, 'install.sh')))
        self.assertTrue(os.path.isfile(os.path.join(ROOT, 'INSTALL.md')))

    def test_images_are_published_on_docker_hub(self) -> None:
        text = self._chapter('Deployment and Packaging')
        self.assertIn('default **smartedgefhdo**', text)
        self.assertIn('hub.docker.com/u/smartedgefhdo', text)
        with open(os.path.join(ROOT, 'api', 'bin', 'config.sh'), encoding='utf-8') as f:
            self.assertIn('PRIVATE_DOCKER_REGISTRY=${PRIVATE_DOCKER_REGISTRY:-smartedgefhdo}', f.read())
        with open(os.path.join(ROOT, 'install.sh'), encoding='utf-8') as f:
            installer = f.read()
        self.assertIn('SEQAM_IMAGE_NAMESPACE:-smartedgefhdo', installer)
        self.assertIn('--build', installer)


APP_PY = os.path.join(ROOT, 'api', 'src', 'edpapi_fh_dortmund_project_emulate', 'app.py')
# annotations of query/path parameters; anything else (pydantic models, Request, WebSocket) is a body or injected
_SIMPLE_TYPES = {'str', 'int', 'float', 'bool', 'datetime', 'NetDirection', 'StatisticsMeasure', 'DeviceType', 'Source'}
_ROUTE_CONSTANTS = {'CommonEventConstants.HEALTH_ROUTE': '/health'}


def _api_routes() -> list[tuple[str, str, list[str], bool]]:
    """(method, path, query/path parameter names, deprecated) for every route in app.py."""
    with open(APP_PY, encoding='utf-8') as f:
        tree = ast.parse(f.read())
    routes = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for dec in node.decorator_list:
            if not (isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute)
                    and isinstance(dec.func.value, ast.Name) and dec.func.value.id == 'app'):
                continue
            method = dec.func.attr
            if method not in ('get', 'post', 'put', 'delete', 'websocket'):
                continue
            arg = dec.args[0]
            path = arg.value if isinstance(arg, ast.Constant) else _ROUTE_CONSTANTS[ast.unparse(arg)]
            params = []
            for a in node.args.args:
                types = set(re.findall(r'\w+', ast.unparse(a.annotation))) - {'None', 'Optional'} if a.annotation else set()
                if types and types <= _SIMPLE_TYPES:
                    params.append(a.arg)
            deprecated = any(k.arg == 'deprecated' and getattr(k.value, 'value', False) for k in dec.keywords)
            routes.append(('WebSocket' if method == 'websocket' else method.upper(), path, params, deprecated))
    return routes


if __name__ == '__main__':
    unittest.main()
