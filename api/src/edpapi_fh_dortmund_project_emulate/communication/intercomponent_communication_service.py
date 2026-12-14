import logging

from starlette.websockets import WebSocket

from edpapi_fh_dortmund_project_emulate.communication.benchmark_listener import BenchmarkListener
from edpapi_fh_dortmund_project_emulate.communication.chat_listener import ChatListener
from edpapi_fh_dortmund_project_emulate.communication.experiment_listener import ExperimentListener
from edpapi_fh_dortmund_project_emulate.metric.net_spy_service import NetSpyService
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import DistributedEndpointGenerator
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import Hello, ComponentType
from edpapi_fh_dortmund_project_emulate.communication.local_resource_fetcher_listener import \
    LocalResourceFetcherListener
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import BackgroundAsyncWorker
from seqam_data_fh_dortmund_project_emulate.net_spy import NetSpyMetrics


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IntercomponentCommunicationService(BackgroundAsyncWorker):
    def __init__(
        self,
        net_spy_service: NetSpyService,
        chat_listener: ChatListener,
        benchmark_listener: BenchmarkListener,
        experiment_listener: ExperimentListener,
        distributed_endpoint_generator: DistributedEndpointGenerator,
    ) -> None:
        self.chat_listener = chat_listener
        self.benchmark_listener = benchmark_listener
        self.experiment_listener = experiment_listener
        self.net_spy_service = net_spy_service
        self.distributed_endpoint_generator = distributed_endpoint_generator

    def start_rabbitmq_consumers(self) -> None:
        self._run_in_background(self.chat_listener.listen())
        self._run_in_background(self.benchmark_listener.listen())
        self._run_in_background(self.experiment_listener.listen())
        self._run_in_background(LocalResourceFetcherListener.instance().listen())

    async def accept(self, websocket: WebSocket) -> None:
        await websocket.accept()

        hello = Hello(**await websocket.receive_json())

        if hello.component_type != ComponentType.chat:
            await self.distributed_endpoint_generator.register_component(hello)

        if hello.component_type == ComponentType.chat:
            await self.chat_listener.accept(websocket, hello)
        elif hello.component_type == ComponentType.net_spy:
            await self._handle_net_spy(websocket, hello)
        elif hello.component_type == ComponentType.benchmark_client:
            await self.benchmark_listener.accept(websocket, hello)
        elif hello.component_type == ComponentType.local_resource_fetcher:
            await LocalResourceFetcherListener.instance().accept(websocket, hello)
        else:
            logger.error(f"Unknown component type: {hello.component_type}")

    async def _handle_net_spy(self, websocket: WebSocket, net_spy_introduced_itself_as: Hello) -> None:
        logger.error(f'net spy introduced itself as {net_spy_introduced_itself_as.component_name}')
        while True:
            net_spy_metrics = NetSpyMetrics(
                **await websocket.receive_json()
            )
            logger.error(f'net spy {net_spy_introduced_itself_as.component_name} metrics: {net_spy_metrics}')
            net_spy_metrics.name = net_spy_introduced_itself_as.component_name
            await self.net_spy_service.save(net_spy_metrics)
