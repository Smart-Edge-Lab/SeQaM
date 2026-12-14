import asyncio
import json
import logging
import os
from typing import Any

import aiohttp

from ModuleManagement.DataModels.event import WatchDeviceEvent
from edpapi_fh_dortmund_project_emulate.five_g_modem import ModemStatus
from edpapi_fh_dortmund_project_emulate.five_g_modem.hash_calculator import calculate_login_hash
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import DistributedEndpointGenerator, \
    device_port
from edpapi_fh_dortmund_project_emulate.communication.local_resource_fetcher_listener import call_resource

logger = logging.getLogger(__name__)


FIVE_G_MODEM_RPC_USER = os.getenv('FIVE_G_MODEM_RPC_USER')
FIVE_G_MODEM_RPC_PASS = os.getenv('FIVE_G_MODEM_RPC_PASS')


class FiveGModemService:
    id = 1
    token = os.getenv('FIVE_G_MODEM_RPC_TOKEN')

    def __init__(
        self,
        distributed_endpoint_generator: DistributedEndpointGenerator,
    ):
        self.distributed_endpoint_generator = distributed_endpoint_generator

    async def get_session_token(self, five_g_modem_rpc_endpoint: str, proxy_url: str | None) -> str | None:
        """
        Performs the full challenge-response authentication to get a session token.
        """
        if not five_g_modem_rpc_endpoint:
            raise Exception('FIVE_G_MODEM_RPC_ENDPOINT must be set')

        # --- 1. Get Challenge ---
        print(f"\n[+] Requesting challenge for user '{FIVE_G_MODEM_RPC_USER}'...")
        challenge_payload = {
            "jsonrpc": "2.0",
            "id": self.id,
            "method": "challenge",
            "params": {"username": FIVE_G_MODEM_RPC_USER}
        }

        challenge_data = await call_resource(
            method='post',
            url=five_g_modem_rpc_endpoint,
            payload=challenge_payload,
            proxy_url=proxy_url,
        )
        self.id += 1

        if 'error' in challenge_data:
            print(f"[!] Error getting challenge: {challenge_data['error']}")
            return None

        result = challenge_data.get('result', {})
        salt = result.get('salt')
        nonce = result.get('nonce')

        print(f"[*] Salt received: {salt}")
        print(f"[*] Nonce received: {nonce}")

        # --- 2. Calculate Hash ---
        print("\n[+] Calculating login hash...")
        if not FIVE_G_MODEM_RPC_USER or not FIVE_G_MODEM_RPC_PASS:
            raise Exception('FIVE_G_MODEM_RPC_USER and FIVE_G_MODEM_RPC_PASS must be set')
        login_hash = calculate_login_hash(FIVE_G_MODEM_RPC_USER, FIVE_G_MODEM_RPC_PASS, salt, nonce)
        print(f"\n[*] Final hash to be sent: {login_hash}")

        # --- 3. Login with Hash ---
        print("\n[+] Attempting login...")
        login_payload = {
            "jsonrpc": "2.0",
            "id": self.id,
            "method": "login",
            "params": {
                "username": FIVE_G_MODEM_RPC_USER,
                "hash": login_hash
            }
        }

        login_data = await call_resource(
            method='post',
            url=five_g_modem_rpc_endpoint,
            payload=login_payload,
            proxy_url=proxy_url,
        )
        self.id += 1
        if 'error' in login_data:
            print(f"[!] Login failed: {login_data['error']}")
            return None

        sid = login_data.get('result', {}).get('sid')
        return str(sid) if sid else None

    async def get_modem_endpoint(self, event: WatchDeviceEvent) -> tuple[str, str|None]:
        device = await self.distributed_endpoint_generator.get_dist_component_info(event.src_device_type, event.src_device_name)

        modem_endpoint = f'http://{device.host}:{device_port(device)}/rpc'
        return modem_endpoint, device.proxy_url

    async def get_modem_status(self, event: WatchDeviceEvent) -> ModemStatus:
        five_g_modem_rpc_endpoint, proxy_url = await self.get_modem_endpoint(event)
        if event.token is not None:
            self.token = event.token
        elif self.token is None:
            self.token = await self.get_session_token(five_g_modem_rpc_endpoint, proxy_url)

        if not five_g_modem_rpc_endpoint:
            raise Exception('FIVE_G_MODEM_RPC_ENDPOINT must be set')

        payload = {
            "jsonrpc": "2.0",
            "id": self.id,
            "method": "call",
            "params": [
                self.token,
                "modem",
                "get_signals",
                {}
            ]
        }
        self.id += 1

        try:
            modem_status_json = await call_resource(
                method='post',
                url=five_g_modem_rpc_endpoint,
                payload=payload,
                proxy_url=proxy_url,
            )
            logger.info(f"[+] Five G modem status (via fetcher): {modem_status_json}")
            return ModemStatus(**modem_status_json)
        except Exception as e:
            logger.error(f"[!] Error getting modem status via fetcher: {e}")
            await asyncio.sleep(3)
            self.token = None
            return await self.get_modem_status(event)
        except aiohttp.ClientResponseError as e:
            logger.error(f"[!] Error getting modem status: {e}")
            await asyncio.sleep(3)
            self.token = None
            return await self.get_modem_status(event)

    async def get_modem_servingcell(self, event: WatchDeviceEvent) -> dict[str, Any]:
        five_g_modem_rpc_endpoint, proxy_url = await self.get_modem_endpoint(event)
        if event.token is not None:
            self.token = event.token
        elif self.token is None:
            self.token = await self.get_session_token(five_g_modem_rpc_endpoint, proxy_url)

        payload = {
            "jsonrpc": "2.0",
            "id": self.id,
            "method": "call",
            "params": [
                self.token,
                "modem",
                "send_at_command",
                {
                    "bus": "0001:01:00.0",
                    "port": "/dev/mhi_DUN",
                    "command": "AT+QENG=\"servingcell\""
                }
            ]
        }
        self.id += 1

        try:
            raw_response = await call_resource(
                method='post',
                url=five_g_modem_rpc_endpoint,
                payload=payload,
                proxy_url=proxy_url,
            )
            logger.info(f"[+] Five G modem servingcell (via fetcher): {raw_response}")
            return self.parse_servingcell(raw_response.get("result", {}).get("response", ""))
        except Exception as e:
            logger.error(f"[!] Error getting modem servingcell via fetcher: {e}")
            return {"lte": None, "5g": None}

    def parse_servingcell(self, raw_response: str) -> dict[str, Any]:
        """
        Parses the raw AT+QENG="servingcell" response from a Quectel modem.
        Returns a dictionary containing the parsed 4G (LTE) and 5G metrics.
        """
        from typing import Any

        # Initialize our result dictionary
        metrics: dict[str, Any] = {
            "lte": None,
            "5g": None
        }

        # Split the raw string by newlines and clean up empty lines
        lines = [line.strip() for line in raw_response.splitlines() if line.strip()]

        for line in lines:
            # We only care about lines containing the actual data
            if not line.startswith("+QENG:"):
                continue

            # Clean up the prefix and split by commas
            # Example line: +QENG: "LTE","FDD",262,01,1A1EF01,17,1300,3,5,5,34BB,-101,-14,-65,12,7,-90,-
            clean_line = line.replace('+QENG: ', '').replace('"', '')
            parts = clean_line.split(',')

            # Parse the LTE Data line
            if len(parts) > 2 and parts[0] == "LTE":
                metrics["lte"] = {
                    "type": parts[0],                 # LTE
                    "fdd_tdd": parts[1],              # FDD
                    "mcc": parts[2],                  # 262
                    "mnc": parts[3],                  # 01
                    "cell_id": parts[4],              # 1A1EF01 (Hex)
                    "pci": int(parts[5]),             # 17 <-- The LTE PCI
                    "earfcn": parts[6],               # 1300
                    "band": parts[7],                 # 3 (Band B3)
                    "rsrp": int(parts[11]),           # -101
                    "rsrq": int(parts[12]),           # -14
                    "rssi": int(parts[13]),           # -65
                    "sinr": int(parts[14]),           # 12
                }

            # Parse the 5G-NSA Data line
            elif len(parts) > 2 and parts[0] == "NR5G-NSA":
                # Example line: +QENG: "NR5G-NSA",262,01,512,-101,14,-11,431070,1,3,0
                metrics["5g"] = {
                    "type": parts[0],                 # NR5G-NSA
                    "mcc": parts[1],                  # 262
                    "mnc": parts[2],                  # 01
                    "pci": int(parts[3]),             # 512 <-- The 5G PCI
                    "rsrp": int(parts[4]),            # -101
                    "sinr": int(parts[5]),            # 14
                    "rsrq": int(parts[6]),            # -11
                    "band": parts[9]                  # 3 (Band n3)
                }

        return metrics
