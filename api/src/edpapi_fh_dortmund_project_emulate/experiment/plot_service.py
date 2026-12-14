import io

import matplotlib.pyplot as plt
import pandas
from matplotlib.ticker import ScalarFormatter, FixedLocator
import numpy as np
from matplotlib.dates import DateFormatter

from edpapi_fh_dortmund_project_emulate.experiment import NetDirection
from seqam_data_fh_dortmund_project_emulate.experiment import ExperimentStatistics
from edpapi_fh_dortmund_project_emulate.span.Span import StatisticsMeasure
from seqam_data_fh_dortmund_project_emulate.span import SpanStatistics
from seqam_data_fh_dortmund_project_emulate.system_state import SystemState


def get_base_timestamp(data: list[ExperimentStatistics], cpu_device: str, net_device: str, span_name: str) -> float:
    timestamps = []
    for segment in data:
        span = next((s for s in (segment.span_statistics or []) if s.name == span_name), None)
        if span:
            timestamps += [span.raw_data[0].timestamp/1_000.0] if span.raw_data else []

        segment_metrics = segment.metrics or []
        cpu_metrics = next((m for m in segment_metrics if m.host == cpu_device), None)
        net_metrics = next((m for m in segment_metrics if m.host == net_device), None)
        timestamps += [cpu_metrics.time, net_metrics.time] if cpu_metrics and net_metrics else []
        if timestamps:
            return min(timestamps)
    return 0


def extract_span(segment: ExperimentStatistics, base_time: float, span_name: str) -> tuple[list[float], list[int], SpanStatistics | None]:
    span = next((s for s in (segment.span_statistics or [])
                 if s.name == span_name), None)
    if not span:
        return [], [], span
    raw = span.raw_data or []
    t = [(d.timestamp / 1_000.0 - base_time) for d in raw]
    y = [d.duration for d in raw]
    return t, y, span


def extract_cpu(metrics: list[SystemState], base_time: float) -> tuple[list[float], list[float]]:
    times = [m.time for m in metrics]
    t = [(t - base_time) for t in times]
    loads = [float(np.mean([x.percentage for x in (m.cpu_state.cpu.cpu_load if m.cpu_state and m.cpu_state.cpu else [])]))
             for m in metrics]
    return t, loads


def extract_net(metrics: list[SystemState], base_time: float, nic: str, net_direction: NetDirection) -> tuple[list[float], list[float]]:
    times = [m.time for m in metrics]
    t = [(ts - base_time) for ts in times]
    bytes_sent = [
        float(
            next(
                (
                    (i.bytes_recv_per_second
                    if net_direction == NetDirection.received else
                    i.bytes_sent_per_second) or 0.0
                    for i in (m.net_state or []) if i.nic == nic
                ), 0.0
            )
        )
        for m in metrics
    ]
    return t, bytes_sent


def get_metrics_for_host(segment: ExperimentStatistics, host: str) -> list[SystemState]:
    return [m for m in (segment.metrics or []) if m.host == host]


def plot_experiment(
    data: list[ExperimentStatistics],
    caption: str,
    cpu_device: str,
    net_device: str,
    net_direction: NetDirection,
    nic: str,
    span_name: str,
    latency_log: bool,
    jitter_window: int,
    statistics_measure: StatisticsMeasure,
) -> bytes:
    base_time = get_base_timestamp(data, cpu_device, net_device, span_name)

    fig, axes = plt.subplots(4, 1, sharex=True, figsize=(10, 12))
    fig.suptitle(caption, fontsize=14)
    colors = plt.rcParams['axes.prop_cycle'].by_key()['color']

    for idx, segment in enumerate(data):
        color = colors[idx % len(colors)]
        # label = [(c or '').split()[0] for c in segment["commands"]]

        # specific span
        t_span, y_span, stats = extract_span(segment, base_time, span_name)
        axes[0].plot(t_span, y_span, color=color)
        if t_span and stats and stats.extra_statistics:
            statistics_value = stats.extra_statistics[statistics_measure.value]
            axes[0].plot(
                [min(t_span), max(t_span)],
                [statistics_value, statistics_value],
                color=color,
                linestyle='dashed',
            )

        rolling_jitter = pandas.Series(y_span).transform(
            lambda x: x.rolling(window=jitter_window, min_periods=1).std()).fillna(0)
        axes[1].plot(t_span, rolling_jitter, color=color)

        # CPU
        cpu_metrics = get_metrics_for_host(segment, cpu_device)
        t_cpu, y_cpu = extract_cpu(cpu_metrics, base_time)
        axes[2].plot(t_cpu, y_cpu, color=color)

        # Network
        net_metrics = get_metrics_for_host(segment, net_device)
        t_net, y_net = extract_net(net_metrics, base_time, nic, net_direction)
        axes[3].plot(t_net, y_net, color=color)

    # formatting
    axes[0].set_ylabel(f'{span_name} (ms)')
    if latency_log:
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

    axes[1].set_ylabel('Jitter')
    if latency_log:
        axes[1].set_yscale('log')
        # # the exact ticks you want:
        # custom_ticks = [200, 300, 400, 600, 1000, 1500, 2000]
        # # use FixedLocator to pin them
        # axes[1].yaxis.set_major_locator(FixedLocator(custom_ticks))
        # format them as plain integers (no 1e3 notation)
        axes[1].yaxis.set_major_formatter(ScalarFormatter())
        axes[1].ticklabel_format(axis='y', style='plain')
    axes[1].grid(True)


    axes[2].set_ylabel('avg CPU load (%)')
    axes[2].grid(True)
    axes[3].set_ylabel(f'bytes {net_direction} on {nic}')
    axes[3].set_xlabel('Time (s)')
    axes[3].grid(True)

    plt.tight_layout()

    # Save to a BytesIO buffer
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=300)
    plt.close(fig)  # Free memory
    buf.seek(0)
    return buf.read()

def plot_energy_experiment(
    data: list[ExperimentStatistics],
    caption: str,
    cpu_device: str,
) -> bytes:
    """Create CPU vs Energy plots from experiment data, colored by mode."""

    import numpy as np
    import matplotlib.pyplot as plt
    import io
    import matplotlib.dates as mdates

    # helper to detect mode from segment commands
    def get_mode(segment: ExperimentStatistics) -> str | None:
        cmd_string = " ".join(segment.commands).lower()
        if "mode:inc" in cmd_string:
            return "inc"
        elif "mode:dec" in cmd_string:
            return "dec"
        else:
            return None

    # separate arrays by mode
    avg_cpu_inc, active_power_inc, voltages_inc, currents_inc, apparent_inc = [], [], [], [], []
    avg_cpu_dec, active_power_dec, voltages_dec, currents_dec, apparent_dec = [], [], [], [], []
    avg_cpu_default, active_power_default, voltages_default, currents_default, apparent_default = [], [], [], [], []

    power_factors = []
    total_energies = []
    total_energies_t = []
    cpu_usages = []
    cpu_usages_t = []

    for segment in data:
        mode = get_mode(segment)

        cpu_usage = [
            np.mean([i.percentage for i in m.cpu_state.cpu.cpu_load])
            for m in (segment.metrics or [])
            if m.host == cpu_device and m.cpu_state and m.cpu_state.cpu
        ]
        if not cpu_usage or not segment.energy_consumption:
            continue

        cpu_usages.extend(cpu_usage)
        cpu_usages_t.extend(
            [m.cpu_state.cpu.t1_datetime for m in (segment.metrics or []) if m.host == cpu_device and m.cpu_state and m.cpu_state.cpu]
        )

        avg_cpu = np.mean(cpu_usage)
        active_power = np.mean([i.Active_Power for i in segment.energy_consumption])
        voltage = np.mean([i.Voltage for i in segment.energy_consumption])
        current = np.mean([i.Current for i in segment.energy_consumption])
        apparent = np.mean([i.Apparent_Power for i in segment.energy_consumption])

        # separate values into mode buckets
        if mode == "inc":
            avg_cpu_inc.append(avg_cpu)
            active_power_inc.append(active_power)
            voltages_inc.append(voltage)
            currents_inc.append(current)
            apparent_inc.append(apparent)
        elif mode == "dec":
            avg_cpu_dec.append(avg_cpu)
            active_power_dec.append(active_power)
            voltages_dec.append(voltage)
            currents_dec.append(current)
            apparent_dec.append(apparent)
        else:
            avg_cpu_default.append(avg_cpu)
            active_power_default.append(active_power)
            voltages_default.append(voltage)
            currents_default.append(current)
            apparent_default.append(apparent)

        power_factors.append(np.mean([i.Power_Factor for i in segment.energy_consumption]))
        total_energies_t.extend([i.time for i in segment.energy_consumption])
        total_energies.extend([i.Total_Energy for i in segment.energy_consumption])

    # create plots
    fig, axs = plt.subplots(3, 2, figsize=(15, 15))
    fig.suptitle(caption)

    # Plot 1: Active Power
    axs[0, 0].plot(avg_cpu_default, active_power_default, 'o-', color='blue', label='default')
    axs[0, 0].plot(avg_cpu_inc, active_power_inc, 'o-', color='red', label='mode:inc')
    axs[0, 0].plot(avg_cpu_dec, active_power_dec, 'o-', color='green', label='mode:dec')
    axs[0, 0].set_title('Active Power vs. CPU Usage')
    axs[0, 0].set_xlabel('Average CPU Usage (%)')
    axs[0, 0].set_ylabel('Active Power (W)')
    axs[0, 0].legend()

    # Plot 2: Voltage
    axs[0, 1].plot(avg_cpu_default, voltages_default, 'o-', color='blue', label='default')
    axs[0, 1].plot(avg_cpu_inc, voltages_inc, 'o-', color='red', label='mode:inc')
    axs[0, 1].plot(avg_cpu_dec, voltages_dec, 'o-', color='green', label='mode:dec')
    axs[0, 1].set_title('Voltage vs. CPU Usage')
    axs[0, 1].set_xlabel('Average CPU Usage (%)')
    axs[0, 1].set_ylabel('Voltage (V)')
    axs[0, 1].legend()

    # Plot 3: Current
    axs[1, 0].plot(avg_cpu_default, currents_default, 'o-', color='blue', label='default')
    axs[1, 0].plot(avg_cpu_inc, currents_inc, 'o-', color='red', label='mode:inc')
    axs[1, 0].plot(avg_cpu_dec, currents_dec, 'o-', color='green', label='mode:dec')
    axs[1, 0].set_title('Current vs. CPU Usage')
    axs[1, 0].set_xlabel('Average CPU Usage (%)')
    axs[1, 0].set_ylabel('Current (A)')
    axs[1, 0].legend()

    # Plot 4: Apparent Power
    axs[1, 1].plot(avg_cpu_default, apparent_default, 'o-', color='blue', label='default')
    axs[1, 1].plot(avg_cpu_inc, apparent_inc, 'o-', color='red', label='mode:inc')
    axs[1, 1].plot(avg_cpu_dec, apparent_dec, 'o-', color='green', label='mode:dec')
    axs[1, 1].set_title('Apparent Power vs. CPU Usage')
    axs[1, 1].set_xlabel('Average CPU Usage (%)')
    axs[1, 1].set_ylabel('Apparent Power (VA)')
    axs[1, 1].legend()

    # Plot 5: CPU Usage timeline
    axs[2, 0].plot(cpu_usages_t, cpu_usages, 'x-', color='blue')
    axs[2, 0].set_title('CPU Usage over time')
    axs[2, 0].set_xlabel('Time')
    axs[2, 0].set_ylabel('CPU Usage')
    axs[2, 0].xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))  # type: ignore

    # Plot 6: Total Energy timeline
    axs[2, 1].plot(total_energies_t, total_energies, 'o-', color='blue')
    axs[2, 1].set_title('Total Energy over time')
    axs[2, 1].set_xlabel('Time')
    axs[2, 1].set_ylabel('Total Energy (kWh)')
    axs[2, 1].xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))  # type: ignore

    plt.tight_layout(rect=(0, 0.03, 1, 0.95))

    # Return image as bytes
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=300)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


