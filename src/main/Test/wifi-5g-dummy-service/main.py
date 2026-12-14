import datetime
import time
import random
import json
from typing import List, Any
from fastapi import FastAPI, Response
from pydantic import BaseModel

app = FastAPI()

class RPCRequest(BaseModel):
    jsonrpc: str
    id: int
    method: str
    params: List[Any]


@app.get("/location")
def location():
    return {
        "GPS": {
            "latitude": random.uniform(-90, 90),
            "longitude": random.uniform(-180, 180),
            "altitude_m": random.uniform(-10, 10),
            "is_valid_fix": random.randint(0, 1),
            "speed_kmh_filtered": random.randint(0, 100),
            "speed_kmh_raw": random.randint(0, 100),
            "pc_time": datetime.datetime.now().isoformat()
        },
    }


@app.get("/metrics")
async def get_metrics():
    """
    Returns Quectel-like metrics with some random variations.
    """
    return {
        "error": None,
        "ok": True,
        "qrsrp_dbm": random.randint(-110, -70),
        "qrsrq_db": random.randint(5, 15),
        "qsinr_db": random.randint(-15, 20),
        "rat": "NR5G",
        "raw": f'+QCSQ:"NR5G",-97,11,-10OK',
        "ts": time.time()
    }

@app.get("/wifi")
@app.get("/wifi/{ue_name}")
async def get_wifi(ue_name: str = "unknown"):
    """
    Returns WiFi metrics as specified in the ticket.
    """
    return {
        "ts": time.time(),
        "wifi": [
            {
                "iface": "wlan0",
                "connected": True,
                "ssid": "MohanAp",
                "bssid": "9c:a2:f4:e6:33:16",
                "freq_mhz": 2447,
                "rssi_dbm": random.randint(-70, -30),
                "tx_bitrate_mbps": 144.4
            },
            {
                "iface": "wlan1",
                "error": "iw failed",
                "detail": "Command '['iw', 'dev', 'wlan1', 'link']' returned non-zero exit status 237."
            }
        ]
    }

@app.post("/rpc")
async def rpc_endpoint(request: RPCRequest):
    """
    Simulates GL.iNet-like /rpc endpoint for modem status.
    """
    if request.method == "call":
        data = {
            "id": request.id,
            "jsonrpc": "2.0",
            "result": {
                "modems": [
                    {
                        "auto_switching": 0,
                        "simcard": {
                            "carrier": "T-Mobile",
                            "mcc": "262",
                            "certification": True,
                            "status": 1,
                            "iccid": "8949000000000000000F",
                            "mnc": "01",
                            "signal": {
                                "rsrq": random.randint(-20, -10),
                                "rsrp": random.randint(-110, -70),
                                "sinr": random.randint(-10, 20),
                                "mode": 0,
                                "strength": random.randint(0, 100),
                                "network_type": "NR5G"
                            }
                        },
                        "switch_status": 0,
                        "current_sim": "1",
                        "network": {
                            "status": 1,
                            "traffic_total": "100GB",
                            "ipv4": {
                                "gateway": "192.168.8.1",
                                "netmask": "255.255.255.0",
                                "dns": ["8.8.8.8", "8.8.4.4"],
                                "ip": f"192.168.8.{random.randint(2, 254)}"
                            }
                        },
                        "bus": "usb"
                    }
                ],
                "new_sms_count": 0
            }
        }
        return Response(content=json.dumps(data), media_type="application/octet-stream")
    
    error_data = {"id": request.id, "jsonrpc": "2.0", "error": {"code": -32601, "message": "Method not found"}}
    return Response(content=json.dumps(error_data), media_type="application/octet-stream")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
