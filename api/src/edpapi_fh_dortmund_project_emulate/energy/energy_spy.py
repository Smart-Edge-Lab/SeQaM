import logging
from datetime import datetime

from ModuleManagement.DataModels.event import WatchDeviceEvent
from edpapi_fh_dortmund_project_emulate.common.DbService import DbService, time_range_clause, limit_clause
from edpapi_fh_dortmund_project_emulate.energy.energy_service import EnergyService
from edpapi_fh_dortmund_project_emulate.energy.mock_energy_service import MockEnergyService
from edpapi_fh_dortmund_project_emulate.migration.migrator import DB_NAME
from seqam_data_fh_dortmund_project_emulate.energy import KeyEnergyConsumptionValues


logger = logging.getLogger(__name__)


class EnergySpy:
    def __init__(self) -> None:
        self.db_service = DbService()

    async def spy_key_energy_consumption_values(self, event: WatchDeviceEvent) -> None:
        energy_data = await (
            MockEnergyService.get_energy_data()
            if event.emulate else
            EnergyService.get_energy_data()
        )
        if not energy_data:
            return

        key_energy_consumption_values = KeyEnergyConsumptionValues.from_sensor_values(
            energy_data.sensor_values
        )
        if not key_energy_consumption_values:
            return

        key_energy_consumption_values.device_name = event.src_device_name
        key_energy_consumption_values.time = datetime.now()
        self.db_service.ainsert_dict(
            f'{DB_NAME}.energy_consumption',
            key_energy_consumption_values.model_dump()
        )

    def get(
        self,
        device_name: str | None = None,
        start_time: int | None = None,
        end_time: int | None = None,
        limit: int | None = 100,
    ) -> list[KeyEnergyConsumptionValues]:
        """
        Get energy consumption records with a given device name
        in a given time range.
        """
        query = f'''
            SELECT
                device_name,
                time,
                Voltage,
                Current,
                Active_Power,
                Apparent_Power,
                Power_Factor,
                Total_Energy
            FROM {DB_NAME}.energy_consumption
            WHERE {
                time_range_clause(start_time, end_time)
                if start_time and end_time else 'TRUE'
            }
            {'AND device_name = {device_name:String}' if device_name else ''}
            {limit_clause(limit)}
        '''

        params = {'device_name': device_name} if device_name else {}

        try:
            res = self.db_service.query(query, params)
        except Exception as e:
            logger.error(f'{e}: {query}')
            raise e

        if not res:
            return []

        return [
            KeyEnergyConsumptionValues(
                device_name=r[0],
                time=r[1],
                Voltage=r[2],
                Current=r[3],
                Active_Power=r[4],
                Apparent_Power=r[5],
                Power_Factor=r[6],
                Total_Energy=r[7],
            )
            for r in res.result_rows
        ]