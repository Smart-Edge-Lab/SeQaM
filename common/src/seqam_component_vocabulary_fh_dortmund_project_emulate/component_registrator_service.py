import asyncio
import logging
import os
from typing import Any

from ModuleManagement.DataModels.event import DeviceType
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import Hello, ComponentType
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import BackgroundAsyncWorker
from seqam_data_fh_dortmund_project_emulate.api_util import api_post


logger = logging.getLogger(__name__)


IS_DRY_RUN = os.getenv('SEQAM_DRY_RUN')
DEVICE_TYPE = os.getenv('SEQAM_DEVICE_TYPE')
DEVICE_NAME = os.getenv('SEQAM_DEVICE_NAME')
DEVICE_HOST = os.getenv('SEQAM_DEVICE_HOST')
DEVICE_CO2_RANK = os.getenv('SEQAM_DEVICE_CO2_RANK', '').strip()
PROXY_URL = os.getenv('SEQAM_PROXY_URL')
K8S_CLUSTER_ID = os.getenv('SEQAM_K8S_CLUSTER_ID')


async def register_me(component_type: ComponentType, port: int) -> Any:
    if (
        (not IS_DRY_RUN)
        and DEVICE_NAME
    ):
        return await api_post(
            '/config/ScenarioConfig.json',
            Hello(
                component_type=component_type,
                component_name=DEVICE_NAME,
                component_host=DEVICE_HOST,
                component_port=port,
                device_type=DeviceType(DEVICE_TYPE),
                device_name=DEVICE_NAME,
                co2_rank=float(DEVICE_CO2_RANK) if DEVICE_CO2_RANK not in (None, '') else None,
                proxy_url=PROXY_URL,
                k8s_cluster_id=K8S_CLUSTER_ID,
            ).model_dump()
        )


class RegistratorService(BackgroundAsyncWorker):

    def __init__(self, component_type: ComponentType, port: int):
        self.component_type = component_type
        self.port = port

    async def register_me(self) -> None:
        self._run_in_background(
            self._registration_loop()
        )

    async def _registration_loop(self) -> None:
        while True:
            try:
                res = await register_me(self.component_type, self.port)
                logger.debug(res)
            except Exception as e:
                logger.error(e, exc_info=True, stack_info=True)
            await asyncio.sleep(5)
