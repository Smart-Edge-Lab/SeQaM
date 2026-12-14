# SeQaM-91 Add support for `Gude Expert Power Control`

Use [API](https://1202.demo.gude-systems.com/en?_gl=1*1c9ikhl*_gcl_au*MTc5NzIzOTczMi4xNzU2NzMwNDA3) to get the energy
consumption status.

Store the status values into a db table.

Add APIs to get the data from the table and to get them in the `GET /experiments/{exp_name}/apps/{app_name}` SeQaM API.

Please generate a pydantic model out of the following json

```json
{
  "inputs": [],
  "adc": [],
  "port_summary": {
    "num_outputs": 4,
    "num_inputs": 0,
    "num_sensors": 1,
    "num_adc": 0,
    "peak_period": 1,
    "batches": 1
  },
  "clock": {
    "running": 1,
    "unixts": 1756892043,
    "correction_coefficient": 0,
    "ntpclient": {
      "source": [
        {
          "lastreply": {
            "unixts": 1733157962,
            "age": 59,
            "delay": 0
          },
          "dns": 2
        },
        {
          "lastreply": {
            "unixts": 0,
            "age": 35,
            "delay": 0
          },
          "dns": 0
        }
      ]
    },
    "systemtime": {
      "hour": 11,
      "minute": 34,
      "second": 3,
      "day": 3,
      "month": 9,
      "year": 2025,
      "dow": 0
    },
    "localtime": {
      "hour": 11,
      "minute": 34,
      "second": 3,
      "day": 3,
      "month": 9,
      "year": 2025,
      "dow": 0
    }
  },
  "ip4": {
    "ipcfg": [
      4,
      "DHCPNOAUTO"
    ],
    "max_sock_cnt": 21
  },
  "ip6": {
    "addr": []
  },
  "phy_regs": {
    "00": "0x3100",
    "01": "0x782d",
    "02": "0x7",
    "03": "0xc0f1",
    "04": "0x101",
    "05": "0xc1e1",
    "06": "0x9",
    "17": "0x2",
    "18": "0x60e0",
    "26": "0x0",
    "27": "0xa",
    "29": "0xc8",
    "30": "0x0",
    "31": "0x1058"
  },
  "http": [
    {
      "taskId": 65550,
      "time": 23593563,
      "locked": 0,
      "free": 0,
      "keep_alive": 1
    },
    {
      "taskId": 65551,
      "time": 23510055,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65552,
      "time": 23510270,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65553,
      "time": 23152856,
      "locked": 0,
      "free": 1,
      "keep_alive": 1
    },
    {
      "taskId": 65554,
      "time": 23221415,
      "locked": 0,
      "free": 1,
      "keep_alive": 1
    },
    {
      "taskId": 65555,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65556,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65557,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65558,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65559,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65560,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65561,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65562,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65563,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65564,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65565,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65566,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65567,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65568,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    },
    {
      "taskId": 65569,
      "time": 0,
      "locked": 0,
      "free": 1,
      "keep_alive": 0
    }
  ],
  "dns_state": {
    "syslog": [
      2
    ],
    "ipacl": [
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0
    ],
    "traps": [
      2,
      0,
      0,
      0,
      0,
      0,
      0,
      0
    ],
    "wdog": [
      2,
      2,
      0,
      0
    ],
    "smtp": [
      2
    ],
    "resolver": [
      {
        "query": null,
        "state": 2,
        "timeout": 4294943703,
        "ttl": 0,
        "result": [
          {
            "ip": "11.11.0.1",
            "af": 1
          }
        ]
      },
      {
        "query": null,
        "state": 2,
        "timeout": 4294943703,
        "ttl": 0,
        "result": [
          {
            "ip": "11.11.0.1",
            "af": 1
          }
        ]
      },
      {
        "query": null,
        "state": 2,
        "timeout": 4294943703,
        "ttl": 0,
        "result": [
          {
            "ip": "11.11.0.1",
            "af": 1
          }
        ]
      },
      {
        "query": null,
        "state": 2,
        "timeout": 4294943703,
        "ttl": 0,
        "result": [
          {
            "ip": "11.11.0.1",
            "af": 1
          }
        ]
      },
      {
        "query": null,
        "state": 2,
        "timeout": 4294943703,
        "ttl": 0,
        "result": [
          {
            "ip": "11.11.0.1",
            "af": 1
          }
        ]
      },
      {
        "query": "1.pool.ntp.org",
        "state": 0,
        "timeout": 109,
        "ttl": 0,
        "result": []
      },
      {
        "query": "martinb1.ccag",
        "state": 0,
        "timeout": 125,
        "ttl": 0,
        "result": []
      },
      {
        "query": null,
        "state": 2,
        "timeout": 4294943703,
        "ttl": 0,
        "result": [
          {
            "ip": "192.168.4.55",
            "af": 1
          }
        ]
      },
      {
        "query": null,
        "state": 2,
        "timeout": 4294943703,
        "ttl": 0,
        "result": [
          {
            "ip": "11.11.0.1",
            "af": 1
          }
        ]
      }
    ]
  },
  "hardware": {
    "num_powerports": 4,
    "num_inputs": 0,
    "num_idt": 1,
    "num_slave_idt": 0,
    "outlet_name": "Power Port",
    "has": {
      "amp_meter": 1,
      "amp_diff": 0,
      "amp_rcmb": 0,
      "amp_neutral": 0,
      "messages": 1,
      "beeper": 0,
      "snmp": 1,
      "gsm": 0,
      "sntp": 0,
      "email": 1,
      "twin": 0,
      "ets": 0,
      "slave": 0,
      "serialconsole": 0,
      "ext12vout": 0,
      "ext3vout": 0,
      "brightness": 0,
      "buttonlock": 1,
      "internal_temp": 0,
      "display": 1,
      "display_sensor_ext": [
        [
          {
            "name": "Blank",
            "vector": "0.5.0.0.0"
          }
        ]
      ],
      "fan": 0,
      "ovp": 1,
      "tlsopts": 1,
      "alt_rel_inp_leds": 0
    },
    "buttons": {
      "ok": 0,
      "select": 0
    },
    "outtype": 1,
    "poe": 0,
    "stopinput": null,
    "dhcp_cont_fail": 0,
    "device_sensors": {
      "device_sensors": []
    },
    "banks": [
      {
        "size": 4,
        "name": "",
        "ports": [
          1,
          2,
          3,
          4
        ],
        "power": 1
      }
    ],
    "single_ovp": 1,
    "power": [
      {
        "inputs": [],
        "outputs": []
      }
    ],
    "powersupply": {
      "inputs": [],
      "extout": []
    },
    "flash": {
      "id": 2041856,
      "page_size": 256,
      "page_num": 32768
    }
  },
  "sensor_values": [
    {
      "type": 1,
      "num": 1,
      "index": 0,
      "options": {
        "sumRowIndex": null,
        "valid": 1
      },
      "values": [
        [
          {
            "v": 230.537000000000006139089236967265605926513671875
          },
          {
            "v": 1.298999999999999932498440102790482342243194580078125,
            "s": 2
          },
          {
            "v": 50.0090000000000003410605131648480892181396484375
          },
          {
            "v": -15.1922794983759121834054894861765205860137939453125
          },
          {
            "v": 329.13636909321002121942001394927501678466796875
          },
          {
            "v": -89.3292456270162773535048472695052623748779296875
          },
          {
            "v": 299.46756299999998418570612557232379913330078125
          },
          {
            "v": 0.9650870331333305518484166896087117493152618408203125
          },
          {
            "v": 62.48318233613593974951072596013545989990234375
          },
          {
            "v": 6.17999999999999971578290569595992565155029296875
          },
          {
            "v": 0.447182336135954983102891446833382360637187957763671875
          },
          {
            "v": 0.069000000000000005773159728050814010202884674072265625
          },
          {
            "v": 41840143
          },
          {
            "v": 62.48899999999999721467247582040727138519287109375
          },
          {
            "v": 0.284999999999999975575093458246556110680103302001953125
          },
          {
            "v": 0.444000000000000005773159728050814010202884674072265625
          },
          {
            "v": 0.04700000000000000011102230246251565404236316680908203125
          },
          {
            "v": 0.01000000000000000020816681711721685132943093776702880859375
          },
          {
            "v": 5.86300000000000043343106881366111338138580322265625
          },
          {
            "v": 0
          },
          {
            "v": 0
          }
        ]
      ]
    },
    {
      "type": 20,
      "num": 1,
      "index": 0,
      "options": {
        "sumRowIndex": null,
        "valid": 1
      },
      "values": [
        [
          [],
          [
            [
              {
                "v": 391
              }
            ]
          ]
        ]
      ]
    },
    {
      "type": 51,
      "num": 1,
      "index": 0,
      "options": {
        "sumRowIndex": null,
        "valid": 1
      },
      "values": [
        [
          {
            "v": 25.32114236066652068757321103475987911224365234375,
            "s": 2,
            "st": [
              22.699999999999999289457264239899814128875732421875,
              25.833173386193578835445805452764034271240234375
            ]
          }
        ]
      ]
    }
  ],
  "version": [
    [
      4,
      5,
      0
    ]
  ],
  "outputs": [
    {
      "name": "Heizung1",
      "state": 0,
      "sw_cnt": 34,
      "type": 1,
      "batch": [
        1200,
        1104,
        2,
        2,
        1,
        137
      ],
      "wdog": [
        1,
        2,
        "192.168.4.55",
        96
      ]
    },
    {
      "name": "Power Port c",
      "state": 1,
      "sw_cnt": 1,
      "type": 1,
      "batch": [
        0,
        0,
        0,
        0,
        0,
        0
      ],
      "wdog": [
        1,
        1,
        "11.11.0.1",
        32
      ]
    },
    {
      "name": "Power Port b",
      "state": 0,
      "sw_cnt": 0,
      "type": 1,
      "batch": [
        0,
        0,
        0,
        0,
        0,
        0
      ],
      "wdog": [
        1,
        3,
        null,
        4
      ]
    },
    {
      "name": "Power Port a",
      "state": 0,
      "sw_cnt": 0,
      "type": 1,
      "batch": [
        0,
        0,
        0,
        0,
        0,
        0
      ],
      "wdog": [
        1,
        3,
        null,
        32
      ]
    }
  ]
}
```

and put it into the `energy.py` file at @api/src/seqam_data_fh_dortmund_project_emulate

please create a unit test at @api/tests that is testing if the example json i gave
you, can be parsed into the pydantic model you created in @api/src/seqam_data_fh_dortmund_project_emulate/energy.py

please create a service class @src/edpapi_fh_dortmund_project_emulate/energy/energy_service.py 
like @src/edpapi_fh_dortmund_project_emulate/five_g_modem/teltonika/modem_service.py
but for getting the `seqam_data_fh_dortmund_project_emulate.energy.EnergyData` from the 
url `http://{GUDE_EXPERT_POWER_CONTROL_URL}/statusjsn.js?components=1&cmd=1&p=1&s=1%27` 
where `GUDE_EXPERT_POWER_CONTROL_URL` should be read from environment variables.

please add a `GET /energy` endpoint to the @src/edpapi_fh_dortmund_project_emulate/app.py
it should expose the data from the 
`edpapi_fh_dortmund_project_emulate.energy.energy_service.EnergyService.get_energy_data`

please update the @src/seqam_data_fh_dortmund_project_emulate/energy.py models according to the
following python dictionary example

```python
{
  'inputs': [],
  'port_summary': {
    'num_outputs': 1,
    'num_inputs': 0,
    'num_sensors': 0,
    'num_adc': 0,
    'peak_period': 1,
    'batches': 0
  },
  'clock': {
    'running': 0,
    'unixts': 858,
    'correction_coefficient': 0.0,
    'ntpclient': {
      'source': [
        {
          'lastreply': {
            'unixts': 0,
            'age': 0,
            'delay': 0
          },
          'dns': 0
        },
        {
          'lastreply': {
            'unixts': 0,
            'age': 0,
            'delay': 0
          },
          'dns': 0
        }
      ]
    },
    'systemtime': {
      'hour': 0,
      'minute': 14,
      'second': 17,
      'day': 1,
      'month': 1,
      'year': 1900,
      'dow': 0
    },
    'localtime': {
      'hour': 1,
      'minute': 14,
      'second': 17,
      'day': 1,
      'month': 1,
      'year': 1900,
      'dow': 0
    }
  },
  'hardware': {
    'num_powerports': 1,
    'num_inputs': 0,
    'num_idt': 1,
    'num_slave_idt': 0,
    'outlet_name': 'Power Port',
    'has': {
      'amp_meter': 1,
      'amp_diff': 0,
      'amp_rcmb': 0,
      'amp_neutral': 0,
      'messages': 1,
      'beeper': 0,
      'snmp': 1,
      'gsm': 0,
      'sntp': 0,
      'email': 1,
      'twin': 0,
      'ets': 0,
      'slave': 0,
      'serialconsole': 0,
      'ext12vout': 0,
      'ext3vout': 0,
      'brightness': 0,
      'buttonlock': 0,
      'internal_temp': 0,
      'display': 0,
      'fan': 0,
      'ovp': 0,
      'tlsopts': 1,
      'alt_rel_inp_leds': 0
    },
    'buttons': {
      'ok': 0,
      'select': None
    },
    'outtype': 1,
    'poe': 0,
    'stopinput': None,
    'dhcp_cont_fail': 4,
    'device_sensors': {
      'device_sensors': {}
    },
    'banks': [
      {
        'size': 1,
        'name': '',
        'ports': [
          1
        ],
        'power': 1,
        'fuse': None
      }
    ],
    'power': [
      {
        'inputs': [],
        'outputs': []
      }
    ],
    'powersupply': {
      'inputs': [],
      'extout': []
    },
    'flash': {
      'id': 15691799,
      'page_size': 256,
      'page_num': 32768
    }
  },
  'sensor_values': [
    {
      'type': 1,
      'num': 1,
      'index': 0,
      'options': {
        'sumRowIndex': None,
        'valid': 1
      },
      'values': [
        [
          {
            'v': 229.97
          },
          {
            'v': 0.0
          },
          {
            'v': 50.05
          },
          {
            'v': 66.7
          },
          {
            'v': 0.0
          },
          {
            'v': 0.0
          },
          {
            'v': 0.0
          },
          {
            'v': 1.0
          },
          {
            'v': 0.017
          },
          {
            'v': 0.006
          },
          {
            'v': 0.016
          },
          {
            'v': 0.006
          },
          {
            'v': 5955
          },
          {
            'v': 0.017
          },
          {
            'v': 0.0
          },
          {
            'v': 0.016
          },
          {
            'v': 0.0
          },
          {
            'v': 0.0
          },
          {
            'v': 0.005
          },
          {
            'v': 0.0
          },
          {
            'v': 0.005
          }
        ]
      ]
    },
    {
      'type': 20,
      'num': 1,
      'index': 0,
      'options': {
        'sumRowIndex': None,
        'valid': 1
      },
      'values': [
        [
          [],
          [
            [
              {
                'v': 391
              }
            ]
          ]
        ]
      ]
    }
  ],
  'version': [
    [
      4,
      5,
      0
    ]
  ],
  'outputs': [
    {
      'name': 'Power Port',
      'state': 1,
      'sw_cnt': 1,
      'type': 1,
      'batch': [
        0,
        0,
        0,
        0,
        0,
        0
      ],
      'wdog': [
        0,
        3,
        None
      ]
    }
  ]
}
```

please create one more pydantic model `KeyEnergyConsumptionValues` with the following fields:

```
Voltage
Current
Active_Power
Apparent_Power
Power_Factor
Total_Energy
```

It should have a constructor taking the `EnergyData.sensor_values` object as input and initializing its fields as follows

Voltage: sensor_values[0].values[0][0].v
This is the current electrical potential supplied to the device.

Current: sensor_values[0].values[0][8].v
This represents the amount of electrical current being drawn by the connected device.

Active Power: sensor_values[0].values[0][9].v
This is the real power being used by the device to do work. For energy consumption analysis, this is one of the most critical values. To get it in Watts, multiply by 1000 (so, 6 Watts).

Apparent Power: sensor_values[0].values[0][10].v
This is the total power in the circuit, which includes both active and reactive power.

Power Factor: sensor_values[0].values[0][18].v
This is the ratio of active power to apparent power. A power factor of 1.0 indicates perfect efficiency. The very low value here suggests the load is highly reactive or very small.

Total Energy: sensor_values[0].values[0][12].v
This is the cumulative energy consumption over time. To convert this to kilowatt-hours (kWh), the standard unit for electricity billing, you would divide by 1000. This value is essential for tracking total energy usage.

Please add a `edpapi_fh_dortmund_project_emulate.energy.energy_service.MockEnergyService` 
that implements a `async def get_energy_data(cls) -> EnergyData | None:` function returning
some sensible random values in the `EnergyData` object.

Please add a db migration file @src/edpapi_fh_dortmund_project_emulate/migration/data/007.sql like 
@src/edpapi_fh_dortmund_project_emulate/migration/data/006.sql creating a Clickhouse table
to store the `KeyEnergyConsumptionValues`

Please implement `edpapi_fh_dortmund_project_emulate.energy.energy_spy.EnergySpy.get`
similar way like i did here `edpapi_fh_dortmund_project_emulate.metric.net_spy_service.NetSpyService.get`

Please add new endpoint to @src/edpapi_fh_dortmund_project_emulate/app.py 
that is calling `edpapi_fh_dortmund_project_emulate.energy.energy_spy.EnergySpy.get`
