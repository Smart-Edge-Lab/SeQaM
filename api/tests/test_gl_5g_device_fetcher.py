from typing import Any

import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock

from ModuleManagement.DataModels.event import WatchDeviceEvent, DeviceType
from edpapi_fh_dortmund_project_emulate.five_g_modem.five_g_modem_service import FiveGModemService
from edpapi_fh_dortmund_project_emulate.five_g_modem import ModemStatus, Result, Signal
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_device_fetchers.gl_5g_device_fetcher import GL5GDeviceFetcher
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import DistributedEndpointGenerator


@pytest.fixture
def watch_device_event() -> WatchDeviceEvent:
    return WatchDeviceEvent(
        src_device_type=DeviceType.five_g_ue,
        src_device_name="test_modem",
        action="watch",
        token="test_token",
        interval=1000
    )

@pytest.fixture
def mock_distributed_endpoint_generator() -> Any:
    mock = MagicMock(spec=DistributedEndpointGenerator)
    mock_device = AsyncMock()
    mock_device.host = "127.0.0.1"
    mock_device.port = 8000
    mock_device.proxy_url = None
    mock.get_dist_component_info = AsyncMock(return_value=mock_device)
    return mock

@pytest.fixture
def mock_five_g_modem_service(mock_distributed_endpoint_generator: Any) -> FiveGModemService:
    service = FiveGModemService(mock_distributed_endpoint_generator)
    return service

def test_fetch_status_merges_servingcell(mock_five_g_modem_service: Any, watch_device_event: Any) -> None:
    # Mock get_modem_status
    mock_signal = Signal(
        slot=1,
        sinr=10,
        rssi=-70,
        strength=80,
        rsrq=-12,
        timestamp=1600000000,
        mode=1,
        rsrp=-95,
        network_type="5G"
    )
    mock_modem_status = ModemStatus(
        id=1,
        jsonrpc="2.0",
        result=Result(level={}, signals=[mock_signal])
    )

    # Mock get_modem_servingcell
    mock_servingcell_data = {
        "lte": None,
        "5g": {
            "type": "NR5G-NSA",
            "mcc": "262",
            "mnc": "01",
            "pci": 512,
            "rsrp": -101,
            "sinr": 14,
            "rsrq": -11,
            "band": "3"
        }
    }

    with patch.object(mock_five_g_modem_service, 'get_modem_status', new_callable=AsyncMock) as mock_status, \
         patch.object(mock_five_g_modem_service, 'get_modem_servingcell', new_callable=AsyncMock) as mock_serving:
        
        mock_status.return_value = mock_modem_status
        mock_serving.return_value = mock_servingcell_data

        fetcher = GL5GDeviceFetcher(mock_five_g_modem_service)
        
        parsed_status = asyncio.run(fetcher.fetch_status(watch_device_event))

    assert parsed_status.PCI == "512"
    assert parsed_status.RSRP == -101.0
    assert parsed_status.SNR == 14.0
    assert parsed_status.RSRQ == -11.0
    assert parsed_status.status == "1"
    assert parsed_status.ip == "5G"
    assert parsed_status.strength == 80
