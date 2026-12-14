please create a dummy fastapi service in @src/main/Test/wifi-5g-dummy-service with two endpoints:

`GET /metrics` outputting sensible random

```json
{"error":null,"ok":true,"qrsrp_dbm":-97,"qrsrq_db":11,"qsinr_db":-10,"rat":"NR5G",
  "raw":"+QCSQ:\"NR5G\",-97,11,-10\r\n\r\nOK","ts":1771320506.5622559}
```

and `GET /wifi` outputting sensible random

```json
{"ts": 1771321921.3927975, "wifi": [{"iface": "wlan0", "connected": true, "ssid": "MohanAp", "bssid": "9c:a2:f4:e6:33:16", "freq_mhz": 2447, "rssi_dbm": -45, "tx_bitrate_mbps": 144.4}, {"iface": "wlan1", "error": "iw failed", "detail": "Command '['iw', 'dev', 'wlan1', 'link']' returned non-zero exit status 237."}]}
```

add also a `docker-compose.yaml` to facilitate running the service.

