import abc

from edpapi_fh_dortmund_project_emulate.metric.router import RouterMetrics
from seqam_data_fh_dortmund_project_emulate.metric.router import RouterLoad
from edpapi_fh_dortmund_project_emulate.metric.router_emulator import EmulatedInterfaceConfig


class RouterService:
    @abc.abstractmethod
    async def get_router_metrics(
        self,
        host: str,
        save_to_db: bool,
        from_cache: bool,
    ) -> RouterMetrics | None:
        """
        Get router metrics for the current instance

        :param host: router IP address
        :param save_to_db: save router metrics to database
        :param from_cache: load router metrics from cache
        :return: router metrics or nothing if router is unreachable
        """

    @abc.abstractmethod
    def get_router_load(
        self,
        router_name: str | None,
        nic: str | None,
        limit: int | None,
        start_time: int | None,
        end_time: int | None,
    ) -> list[RouterLoad]:
        """
        Get `limit` last observations of the router load
        :param router_name: router name
        :param nic: network interface name
        :param limit: number of last observations
        :param start_time: start time
        :param end_time: end time
        :return:
        """

    @abc.abstractmethod
    def get_router_emulator_config(self, router_name: str) -> dict[str, EmulatedInterfaceConfig] | None:
        """
        Get router emulator configuration
        :param router_name:
        :return:
        """

    @abc.abstractmethod
    def update_router_emulator_config(
            self, router_name: str, config: dict[str, EmulatedInterfaceConfig]
    ) -> dict[str, EmulatedInterfaceConfig] | None:
        """
        Update router emulator configuration
        :param router_name:
        :param config:
        :return:
        """
