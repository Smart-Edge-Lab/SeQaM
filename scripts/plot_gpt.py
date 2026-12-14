#!/usr/bin/env python3
import os

import requests
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter, FixedLocator
import numpy as np

LATENCY_LOG = True
MODE, EXPERIMENT_NAME = 1, "One-minute Test-30.04.2025T10:18:09"
# MODE, EXPERIMENT_NAME = 1, "One-minute Test-30.04.2025T09:50:12"
# MODE, EXPERIMENT_NAME = 1, "One-minute Test-30.04.2025T08:38:01"
# MODE, EXPERIMENT_NAME = 1, 'One-minute Test. Mode 1-29.04.2025T11:39:48'  # Mode 1
# MODE, EXPERIMENT_NAME = 2, 'One-minute Test-28.04.2025T14:09:38'  # Mode 2
HOST = "server2.server"


# Get the directory where the script is located
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def fetch_data():
    url = (
        f'http://10.20.174.144:8000'
        f'/experiments/{EXPERIMENT_NAME}'
        '/apps/demo-dnn-partitioning'
        '?extra_statistics=false&raw_data=true&all=false&nanos=false'
    )
    resp = requests.get(url)
    resp.raise_for_status()
    return resp.json()

def get_all_timestamps(data):
    timestamps = []
    segment = data[0]
    span = next((s for s in segment.get('span_statistics', []) if s.get('name') == 'e2e-latency'), None)
    if span:
        timestamps += [span['raw_data'][0]['timestamp']/1_000.0]

    metrics = next((m for m in segment.get('metrics', []) if m.get('host') == HOST))
    timestamps += [metrics['time']]
    return timestamps

def extract_span(segment, base_time, span_name='e2e-latency'):
    span = next((s for s in segment.get('span_statistics', [])
                 if s.get('name') == span_name), None)
    if not span:
        return [], []
    raw = span['raw_data']
    t = [(d['timestamp'] / 1_000.0 - base_time) for d in raw]
    y = [d['duration'] for d in raw]
    return t, y

def extract_cpu(metrics, base_time):
    times = [m['time'] for m in metrics]
    t = [(t - base_time) for t in times]
    loads = [np.mean([x['percentage'] for x in m['cpu_state']['cpu']['cpu_load']])
             for m in metrics]
    return t, loads

def extract_net(metrics, base_time, nic='ens18'):
    times = [m['time'] for m in metrics]
    t = [(ts - base_time) for ts in times]
    bytes_sent = [
        next((i.get('bytes_recv_per_second'))
             for i in m.get('net_state', []) if i.get('nic') == nic)
        for m in metrics
    ]
    return t, bytes_sent

def get_metrics_for_host(segment, host=HOST):
    return [m for m in segment.get('metrics', []) if m.get('host') == host]

def main():
    data = fetch_data()
    all_times = get_all_timestamps(data)
    print('all_times', all_times)
    base_time = min(all_times)

    fig, axes = plt.subplots(3, 1, sharex=True, figsize=(10, 8))
    fig.suptitle(f"Mode {MODE}", fontsize=14)
    colors = plt.rcParams['axes.prop_cycle'].by_key()['color']

    for idx, segment in enumerate(data):
        color = colors[idx % len(colors)]
        label = [(c or '').split()[0] for c in segment["commands"]]

        # e2e-latency spans
        t_span, y_span = extract_span(segment, base_time, 'e2e-latency')
        axes[0].plot(t_span, y_span, color=color)

        # CPU
        metrics = get_metrics_for_host(segment, HOST)
        t_cpu, y_cpu = extract_cpu(metrics, base_time)
        axes[1].plot(t_cpu, y_cpu, color=color)

        # Network
        t_net, y_net = extract_net(metrics, base_time, 'ens18')
        axes[2].plot(t_net, y_net, color=color)

    # formatting
    axes[0].set_ylabel('e2e-latency (ms)')
    if LATENCY_LOG:
        axes[0].set_yscale('log')
        # the exact ticks you want:
        custom_ticks = [200, 300, 400, 600, 1000, 1500, 2000]

        # use FixedLocator to pin them
        axes[0].yaxis.set_major_locator(FixedLocator(custom_ticks))

        # format them as plain integers (no 1e3 notation)
        axes[0].yaxis.set_major_formatter(ScalarFormatter())
        axes[0].ticklabel_format(axis='y', style='plain')

        # if you’d like little minor ticks between, you can still add them:
        # from matplotlib.ticker import LogLocator
        # axes[0].yaxis.set_minor_locator(LogLocator(base=10.0, subs='auto'))
        # axes[0].tick_params(which='minor', length=3)
    axes[0].grid(True, which='both')

    axes[1].set_ylabel('avg CPU load (%)')
    axes[1].grid(True)
    axes[2].set_ylabel('bytes sent on ens18')
    axes[2].set_xlabel('Time (s)')
    axes[2].grid(True)

    plt.tight_layout()
    # Build the full path to the PNG file
    save_path = os.path.join(SCRIPT_DIR, f"one_minute_experiment-{MODE}.png")
    plt.savefig(save_path, dpi=300)
    plt.show()

if __name__ == '__main__':
    main()
