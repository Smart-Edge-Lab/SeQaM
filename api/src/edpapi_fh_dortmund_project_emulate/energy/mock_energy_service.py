import asyncio
import logging
import random
import time

from seqam_data_fh_dortmund_project_emulate.energy import EnergyData

logger = logging.getLogger(__name__)


class MockEnergyService:
    """
    A mock service to generate random but sensible energy data for testing and development.
    """
    _total_energy_counter = 5955.0  # Start with a base value from a previous example

    @classmethod
    async def get_energy_data(cls) -> EnergyData | None:
        """
        Generates a mock EnergyData object with randomized key consumption values.
        """
        await asyncio.sleep(random.uniform(0.01, 0.05))  # Simulate network latency

        # Create a list of 21 sensor value dictionaries
        sensor_values_list = [{'v': 0.0} for _ in range(21)]

        # Populate key values with sensible random data
        sensor_values_list[0]['v'] = random.uniform(228.0, 232.0)  # Voltage
        sensor_values_list[8]['v'] = random.uniform(0.0, 1.5)      # Current
        sensor_values_list[9]['v'] = random.uniform(0.0, 0.35)     # Active Power (kW)
        sensor_values_list[10]['v'] = random.uniform(0.0, 0.4)    # Apparent Power (kVA)
        sensor_values_list[18]['v'] = random.uniform(0.85, 1.0)   # Power Factor

        # Make Total Energy cumulative for the lifetime of the mock service
        cls._total_energy_counter += random.uniform(0.0001, 0.001)
        sensor_values_list[12]['v'] = cls._total_energy_counter   # Total Energy

        mock_data_dict = {
            'inputs': [],
            'port_summary': {'num_outputs': 1, 'num_inputs': 0, 'num_sensors': 0, 'num_adc': 0, 'peak_period': 1, 'batches': 0},
            'clock': {
                'running': 1,
                'unixts': int(time.time()),
                'correction_coefficient': 0.0,
                'ntpclient': {'source': [{'lastreply': {'unixts': 0, 'age': 0, 'delay': 0}, 'dns': 0}] * 2},
                'systemtime': {'hour': 12, 'minute': 0, 'second': 0, 'day': 1, 'month': 1, 'year': 2025, 'dow': 3},
                'localtime': {'hour': 13, 'minute': 0, 'second': 0, 'day': 1, 'month': 1, 'year': 2025, 'dow': 3}
            },
            'hardware': {
                'num_powerports': 1, 'num_inputs': 0, 'num_idt': 1, 'num_slave_idt': 0, 'outlet_name': 'Power Port',
                'has': {
                    'amp_meter': 1, 'amp_diff': 0, 'amp_rcmb': 0, 'amp_neutral': 0, 'messages': 1, 'beeper': 0, 'snmp': 1,
                    'gsm': 0, 'sntp': 0, 'email': 1, 'twin': 0, 'ets': 0, 'slave': 0, 'serialconsole': 0, 'ext12vout': 0,
                    'ext3vout': 0, 'brightness': 0, 'buttonlock': 0, 'internal_temp': 0, 'display': 0, 'fan': 0, 'ovp': 0,
                    'tlsopts': 1, 'alt_rel_inp_leds': 0
                },
                'buttons': {'ok': 0, 'select': None}, 'outtype': 1, 'poe': 0, 'stopinput': None, 'dhcp_cont_fail': 4,
                'device_sensors': {'device_sensors': {}},
                'banks': [{'size': 1, 'name': '', 'ports': [1], 'power': 1, 'fuse': None}],
                'power': [{'inputs': [], 'outputs': []}],
                'powersupply': {'inputs': [], 'extout': []},
                'flash': {'id': 15691799, 'page_size': 256, 'page_num': 32768}
            },
            'sensor_values': [
                {'type': 1, 'num': 1, 'index': 0, 'options': {'sumRowIndex': None, 'valid': 1}, 'values': [sensor_values_list]},
                {'type': 20, 'num': 1, 'index': 0, 'options': {'sumRowIndex': None, 'valid': 1}, 'values': [[[], [[{'v': 391}]]]]}
            ],
            'version': [[4, 5, 0]],
            'outputs': [{'name': 'Power Port', 'state': 1, 'sw_cnt': 1, 'type': 1, 'batch': [0, 0, 0, 0, 0, 0], 'wdog': [0, 3, None]}]
        }

        try:
            return EnergyData(**mock_data_dict)  # type: ignore
        except Exception:
            logger.error("Failed to parse mock data into EnergyData model.", exc_info=True)
            return None