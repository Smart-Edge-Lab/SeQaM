import abc
import os
from typing import Any

from pydantic import BaseModel

from Utilities.JsonReader import JsonReader
from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheServiceFactory
from seqam_data_fh_dortmund_project_emulate.config import ExperimentConfig
from seqam_data_fh_dortmund_project_emulate.experiment import ExperimentStatistics
from seqam_data_fh_dortmund_project_emulate.span import Span
from ModuleManagement.configuration_aware import ConfigurationAware
from ModuleManagement.DataModels.event import Source


class ExperimentService(ConfigurationAware):
    EXPERIMENT_CONFIG = "ExperimentConfig.json"
    
    def __init__(self) -> None:
        super().__init__()
        file_path = os.path.join(self._home_path_, self.EXPERIMENT_CONFIG)
        self.experiment_reader = JsonReader(file_path)
        self.experiment_config_cache = CacheServiceFactory.get(self.__class__.__name__, BaseModel)

    async def setup(self) -> None:
        if not await self.experiment_config_cache.get(self.EXPERIMENT_CONFIG):
            await self.experiment_config_cache.set_json(
                self.EXPERIMENT_CONFIG,
                self.experiment_reader.readFile()
            )

    @abc.abstractmethod
    def get_experiments(self) -> list[str]:
        """
        Get names of conducted experiments

        :param app_name: application name

        :returns: list of experiment names
        """

    @abc.abstractmethod
    def get_experiment_by_name(self, name: str) -> list[Span]:
        """
        Gets details of the experiment steps

        :param name: name of the experiment

        :returns: details of every experiment step
        """

    @abc.abstractmethod
    def get_experiment_statistics_for_app(
        self,
        exp_name: str,
        app_name: str,
        extra_statistics: bool = False,
        raw_data: bool = False,
        nanos: bool = False,
        experiment_segments: list[ExperimentStatistics] | None = None,
        include: list[str] | None = None,
        minimal_segment_duration: float = 1000.0,
    ) -> list[ExperimentStatistics]:
        """
        Get span time statistics for given app during the specified experiment

        :param exp_name: experiment name
        :param app_name: application name
        :param extra_statistics: calculate additional statistics using pandas
        :param raw_data: return raw span data
        :param nanos: return durations in nanoseconds
        :param experiment_segments: possible available experimental segments
        :param include: include fields
        :param minimal_segment_duration: minimal segment duration

        :returns: details of app span durations during every step of the experiment
        """

    async def get_experiment_config(self, source: Source) -> ExperimentConfig:
        res: dict[Any, Any] = {}
        if source == Source.file:
            res = self.experiment_reader.readFile()
        elif source == Source.cache:
            res = await self.experiment_config_cache.get_json(
                self.EXPERIMENT_CONFIG
            )
        return ExperimentConfig(**res)
    
    async def update_experiment_config(self, config: ExperimentConfig) -> ExperimentConfig:
        await self.experiment_config_cache.set_json(
            self.EXPERIMENT_CONFIG,
            config.model_dump()
        )
        return config
    