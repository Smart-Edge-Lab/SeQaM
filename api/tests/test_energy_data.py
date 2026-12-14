
import json
import unittest

import pytest
from seqam_data_fh_dortmund_project_emulate.energy import EnergyData


json_string = '''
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
'''


class EnergyDataTest(unittest.TestCase):
    def test_parse_energy_data(self) -> None:
        # Load the JSON data
        data = json.loads(json_string)

        # Parse the data into the Pydantic model
        try:
            energy_data = EnergyData(**data)
            assert energy_data is not None
            assert energy_data.port_summary.num_outputs == 4
            assert len(energy_data.outputs) == 4
            assert energy_data.outputs[0].name == "Heizung1"
        except Exception as e:
            pytest.fail(f"Pydantic model failed to parse JSON data: {e}")
