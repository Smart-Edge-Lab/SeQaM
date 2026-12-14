import asyncio
import random
import subprocess
import sys
import time

import re
import os
from typing import Any

from websockets.asyncio.client import connect
from prometheus_client import start_http_server, Gauge


PACKAGE_DIR = os.path.dirname(__file__)

ROOT_PATH = os.path.abspath(
    os.path.join(PACKAGE_DIR, "..")
)
sys.path.insert(0, ROOT_PATH)

from seqam_data_fh_dortmund_project_emulate.net_spy import NetSpyData, NetSpyMetrics
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import Hello, ComponentType
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import now_with_tz


SHELL_SCRIPTS_DIR = os.getenv("SHELL_SCRIPTS_DIR") or PACKAGE_DIR
os.chdir(SHELL_SCRIPTS_DIR)

tcpdump_script = os.path.abspath(
    os.path.join(SHELL_SCRIPTS_DIR, "tcpdump_script.sh")
)
tcpdump_args = ["1"]

tcpdump_stop_script = os.path.abspath(
    os.path.join(SHELL_SCRIPTS_DIR, "tcpdump_stop_script.sh")
)

remove_script = os.path.abspath(
    os.path.join(SHELL_SCRIPTS_DIR, "removeCaps.sh")
)
remove_args = ["1"]


SEQAM_NET_SPY_IP_DST=os.getenv("SEQAM_NET_SPY_IP_DST", "10.20.232.33/28")
SEQAM_NET_SPY_IP_SRC=os.getenv("SEQAM_NET_SPY_IP_SRC", "10.20.232.33/28")


def _float_or_nan(some: Any) -> float:
    try:
        return float(some)
    except ValueError:
        return float('nan')


async def start_capture_pcapfile():
    tcpdump_process = subprocess.Popen(["bash", tcpdump_script] + tcpdump_args)
    await asyncio.sleep(1)
    tcpdump_stop_process = subprocess.Popen(["bash", tcpdump_stop_script])


def list_files(directory: str, extension: str) -> list[str]:
    try:
        # List all files and directories in the given directory
        entries = os.listdir(directory)
        
        # Filter out only CSV files
        pcap_files = [
            entry for entry in entries
            if entry.lower().endswith(extension)
               and os.path.isfile(os.path.join(directory, entry))
        ]
        
        return pcap_files
    except Exception as e:
        print(f"Error: {e}")
        return []

def list_pcap_files(directory):
    return list_files(directory, '.pcap')


def list_out_files(directory):
    return list_files(directory, '.cap')


def prepare_p_cap_file(outfile: str, filename: str, ip_filter: str):
    output_filename_up = outfile.replace(".pcap", ".cap")

    command = [
        "tshark",
        "-r", filename,
        "-w", output_filename_up,
        "-Y", ip_filter  # Apply display filter with the source IPs
    ]

    # command = ["sudo", "-S", "tshark", "-r", filename, "-w", output_filename]
    #    print("command is ", command)
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True)
    print(result)


def prepare_p_cap_files():
    pcap_files = list_pcap_files(directory_path)
    for elem in pcap_files:
       filename = str(elem)
       outfile_up="up_"+filename
       #ipsrc=f"ip.src == 192.168.6.3"
       ip_filter_up = f"(ip.dst == {SEQAM_NET_SPY_IP_DST})"
       prepare_p_cap_file(outfile_up, filename, ip_filter_up)
       #command = ["sudo", "-S", "tshark", "-r", filename, "-w", output_filename]
       #    print("command is ", command)

       outfile_down="down_"+filename
       #ipsrc=f"ip.src == 192.168.6.3"
       ip_filter_down = f"(ip.src == {SEQAM_NET_SPY_IP_SRC})"
       #ip_filter = f"(ip.src == {ipsrc1}) && (icmp)"
       prepare_p_cap_file(outfile_down, filename, ip_filter_down)


def clean_numeric_value_packet_rate(value):
        """Cleans a metric string by removing non-numeric parts and converting it to float."""
        if value:
            # Remove commas, non-numeric characters, and convert to float
            return float(value.replace(".", "").split()[0])
        return None

def clean_numeric_value2(value):
        """Cleans a metric string by removing non-numeric parts and converting it to float."""
        if value:
            # Remove commas, non-numeric characters, and convert to float
            return float(value.replace(",", ".").split()[0])
        return None

def clean_numeric_value(value):
    """Cleans a metric string by removing non-numeric parts and converting it to float."""
    if value:
        # Check if the value is numeric before processing
        cleaned_value = value.replace(",", ".").split()[0]
        
        # If the cleaned value is not numeric, return None
        if cleaned_value.lower() == "n/a" or not cleaned_value.replace('.', '', 1).isdigit():
            return None
        
        # Convert to float
        return float(cleaned_value)
    return None


# Function to extract specific label and return its value
def parse_metric(output, label, full_line=False):
        """Extracts a specific label and its value from the capinfos output."""
        for line in output.splitlines():
            if label in line:
                # If full_line is True, return the entire content after the colon
                return line.split(":")[-1].strip() if not full_line else line.split(":", 1)[1].strip()
        return None
    
def parse_human_readable_number(s):
    s = s.strip().lower()
    multiplier = 1

    if s.endswith('k'):
        multiplier = 1_000
        s = s[:-1]
    elif s.endswith('m'):
        multiplier = 1_000_000
        s = s[:-1]
    elif s.endswith('g'):
        multiplier = 1_000_000_000
        s = s[:-1]

    try:
        return int(float(s) * multiplier)
    except ValueError:
        print(f"Error parsing number from: '{s}'")
        return 0


def extract_packet_count(capinfos_output):
    # Regular expression to match "Number of packets = 17289"
    pattern = r"Number of packets\s*=\s*(\d+)"
    match = re.search(pattern, capinfos_output)
    
    if match:
        return int(match.group(1))
    else:
        return None


def extract_numeric_value(text):
    match = re.search(r'\d+', text)
    return int(match.group()) if match else None


def extract_data_size(capinfos_output):
    # Regular expression to match "Data size" with different units
    data_size_pattern = r"File size:\s+([\d.,]+)\s*(\w+)"
    data_size_match = re.search(data_size_pattern, capinfos_output)
    
    if data_size_match:
        # Replace EU-style thousands separator with nothing
        value_str = data_size_match.group(1).replace('.', '').replace(',', '.')
        value = float(value_str)
        unit = data_size_match.group(2).lower()

        # Convert to MB
        if unit == "bytes":
            value_in_mb = value / (1024 * 1024)
        elif unit == "kb":
            value_in_mb = value / 1024
        elif unit == "mb":
            value_in_mb = value
        else:
            value_in_mb = None  # Handle unexpected units if necessary
        
        return round(value_in_mb, 3)
    else:
        return None


def extract_data_rate2(capinfos_output):
    # Regular expressions to match "Data size" and "Data bit rate"
   
    data_rate_pattern = r"Data bit rate:\s+([\d.]+\s*[\w/]+)"   
    data_rate_match = re.search(data_rate_pattern, capinfos_output)    
    data_rate = data_rate_match.group(1) if data_rate_match else "Not found"
    
    return data_rate


def clean_capture_value(value):
    """Cleans a metric string by removing non-numeric parts and converting it to float."""
    value = value.replace(",", ".")  # Replace comma with dot
    value = float(value.split()[0])  # Extract the number and convert to float
    return value 


def read_up_p_cap_files() -> NetSpyData:
    filename = str("up_dump.cap")
    return get_net_spy_data_from_p_cap_files(filename)


def get_net_spy_data_from_p_cap_files(filename) -> NetSpyData:
    if not os.path.exists(filename):
        print("File not found: ", filename)
        return NetSpyData(
            data_size_mb=0.0,
            avg_packet_size=0.0,
            avg_packet_rate=0.0,
            packet_count=0.0,
            throughput=0.0,
            utilization=0.0,
        )
    if os.getenv('SEQAM_NET_SPY_MOCK', False):
        return NetSpyData(
            data_size_mb=_float_or_nan(random.randint(100, 1000)),
            avg_packet_size=_float_or_nan(random.randint(1024, 4096)),
            avg_packet_rate=_float_or_nan(random.randint(10, 100)),
            packet_count=_float_or_nan(random.randint(10, 100)),
            throughput=_float_or_nan(random.randint(1000, 10000)),
            utilization=_float_or_nan(random.randint(0, 100)),
        )
    bandwidth = 1000
    command = ["capinfos", filename]
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode == 0:
        output = result.stdout
    else:
        print("Error running capinfos:", result.stderr)
        output = ""
    number_of_packets = parse_metric(output, "Number of packets")
    try:
        noff = int(float(number_of_packets) * 1000)  # Convert and scale up
    except ValueError as e:
        print("Error converting number_of_packets to int:", e)
        noff = parse_human_readable_number(number_of_packets)
        #noff = 0;
    if noff <= 1:
        print("Error no packets:", result.stderr)
        return NetSpyData(
            data_size_mb=0.0,
            avg_packet_size=0.0,
            avg_packet_rate=0.0,
            packet_count=_float_or_nan(number_of_packets),
            throughput=0.0,
            utilization=0.0,
        )
    else:

        capture_duration = parse_metric(output, "Capture duration")

        capture_duration = clean_capture_value(capture_duration)

        data_size_mb = extract_data_size(output)
        if data_size_mb <= 0:
            throughput = 0
            utilization = 0
            print("Warning: data_size_mb is zero or negative. Throughput and utilization set to 0.")
        else:
            # Check capture_duration to avoid division by zero
            if capture_duration > 0:
                throughput = (data_size_mb * 8) / capture_duration  # Mbps
            else:
                throughput = 0
                print("Warning: capture_duration is zero. Throughput set to 0.")

            # Check bandwidth to avoid division by zero
            if bandwidth > 0:
                utilization = int((throughput / bandwidth) * 100)  # Percentage
            else:
                utilization = 0
            print("Warning: bandwidth is zero. Utilization set to 0.")

        print(f"Throughput: {throughput} Mbps")
        print(f"Utilization: {utilization}%")

        # data_size_mb = parse_metric(output, "Data size")
        first_packet_time = parse_metric(output, "First packet time", full_line=True)
        avg_packet_size_bytes = parse_metric(output, "Average packet size")

        avg_packet_rate_packets_per_s = parse_metric(output, "Average packet rate")

        if first_packet_time:
            first_packet_time = first_packet_time.split(",")[0]  # Remove the fraction after the comma

        # Clean and convert numeric values where applicable
        avg_packet_size_bytes = clean_numeric_value(avg_packet_size_bytes)
        avg_packet_rate_packets_per_s = clean_numeric_value_packet_rate(avg_packet_rate_packets_per_s)

        packet_count = extract_packet_count(output)

        # Print the results with proper formatting
        print(f"Data Size: {data_size_mb}")
        print(f"First Packet Time: {first_packet_time}")
        print(f"Average Packet Size (bytes): {avg_packet_size_bytes}")
        print(f"Average Packet Rate (packets/s): {avg_packet_rate_packets_per_s}")
        print(f"Number of Packets: {packet_count}")
        print(f"Throughput : {throughput}")
        print(f"capture_duration : {capture_duration}")
        print(f"Utilization : {utilization}")

        return NetSpyData(
            data_size_mb=_float_or_nan(data_size_mb),
            avg_packet_size=_float_or_nan(avg_packet_size_bytes),
            avg_packet_rate=_float_or_nan(avg_packet_rate_packets_per_s),
            packet_count=_float_or_nan(packet_count),
            throughput=_float_or_nan(throughput),
            utilization=_float_or_nan(utilization),
        )
        
def get_net_spy_data_from_p_cap_files3(filename) -> NetSpyData:
    def default_data(message="") -> NetSpyData:
        if message:
            print(f"[Recovery] {message}")
        return NetSpyData(
            data_size_mb=0.0,
            avg_packet_size=0.0,
            avg_packet_rate=0.0,
            packet_count=0.0,
            throughput=0.0,
            utilization=0.0,
        )

    # Recovery loop: try to handle failure and retry once
    for attempt in range(2):  # 1 original + 1 recovery attempt
        if not os.path.exists(filename):
            if attempt == 0:
                print(f"[Warning] File not found: {filename}. Attempting recovery...")
                # Try a recovery action, like waiting briefly or regenerating file
                time.sleep(2)  # Wait to give file generation a chance
                continue  # Retry
            return default_data("File not found after recovery attempt.")

        command = ["capinfos", filename]
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        if result.returncode != 0:
            if attempt == 0:
                print(f"[Warning] capinfos failed: {result.stderr.strip()} — retrying...")
                time.sleep(1)  # Recovery wait
                continue
            return default_data("capinfos failed after retry.")

        output = result.stdout
        number_of_packets_str = parse_metric(output, "Number of packets")
        if not number_of_packets_str:
            if attempt == 0:
                print(f"[Warning] 'Number of packets' not found in output. Retrying parse...")
                time.sleep(1)
                continue
            return default_data("Could not parse number of packets after recovery.")

        try:
            noff = int(float(number_of_packets_str) * 1000)
        except ValueError:
            noff = parse_human_readable_number(number_of_packets_str)

        if noff <= 1:
            return default_data("Too few packets to compute statistics.")

        # If we got this far, proceed to parse metrics
        break

    capture_duration = parse_metric(output, "Capture duration")
    capture_duration = clean_capture_value(capture_duration) if capture_duration else 0

    data_size_mb = extract_data_size(output) or 0
    throughput = (data_size_mb * 8 / capture_duration) if capture_duration else 0
    utilization = (throughput / 1000 * 100) if throughput > 0 else 0

    first_packet_time = parse_metric(output, "First packet time", full_line=True)
    avg_packet_size_bytes = clean_numeric_value(parse_metric(output, "Average packet size"))
    avg_packet_rate_packets_per_s = clean_numeric_value_packet_rate(parse_metric(output, "Average packet rate"))
    packet_count = extract_packet_count(output) or 0

    return NetSpyData(
        data_size_mb=_float_or_nan(data_size_mb),
        avg_packet_size=_float_or_nan(avg_packet_size_bytes),
        avg_packet_rate=_float_or_nan(avg_packet_rate_packets_per_s),
        packet_count=_float_or_nan(packet_count),
        throughput=_float_or_nan(throughput),
        utilization=_float_or_nan(utilization),
    )

def get_net_spy_data_from_p_cap_files2(filename) -> NetSpyData:
    all_times = 2
    while True:
        if not os.path.exists(filename):
            print(f"[Waiting] File not found: {filename}. Retrying in {all_times}s...")
            time.sleep(all_times)
            continue

        command = ["capinfos", filename]
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        if result.returncode != 0:
            print(f"[Retry] capinfos failed: {result.stderr.strip()} — retrying in {all_times}s...")
            time.sleep(all_times)
            continue

        output = result.stdout
        number_of_packets_str = parse_metric(output, "Number of packets")
        if not number_of_packets_str:
            print(f"[Retry] 'Number of packets' not found in capinfos output. Retrying in {all_times}s...")
            time.sleep(all_times)
            continue

        try:
            noff = int(float(number_of_packets_str) * 1000)
        except ValueError:
            noff = parse_human_readable_number(number_of_packets_str)

        if noff <= 1:
            print(f"[Retry] Too few packets ({noff}). Waiting for more data...")
            print(f"n_off: {number_of_packets_str}")
            time.sleep(all_times)
            continue

        # Valid packet count, proceed to parse metrics
        break

    capture_duration = parse_metric(output, "Capture duration")
    capture_duration = clean_capture_value(capture_duration) if capture_duration else 0

    data_size_mb = extract_data_size(output) or 0
    throughput = (data_size_mb * 8 / capture_duration) if capture_duration else 0
    utilization = (throughput / 1000 * 100) if throughput > 0 else 0

    first_packet_time = parse_metric(output, "First packet time", full_line=True)
    avg_packet_size_bytes = clean_numeric_value(parse_metric(output, "Average packet size"))
    avg_packet_rate_packets_per_s = clean_numeric_value_packet_rate(parse_metric(output, "Average packet rate"))
    packet_count = extract_packet_count(output) or 0

    return NetSpyData(
        data_size_mb=_float_or_nan(data_size_mb),
        avg_packet_size=_float_or_nan(avg_packet_size_bytes),
        avg_packet_rate=_float_or_nan(avg_packet_rate_packets_per_s),
        packet_count=_float_or_nan(packet_count),
        throughput=_float_or_nan(throughput),
        utilization=_float_or_nan(utilization),
    )




def read_dn_p_cap_files() -> NetSpyData:
    filename = str("down_dump.cap")
    return get_net_spy_data_from_p_cap_files(filename)


def remove_p_cap_files():
       remove_process = subprocess.Popen(["bash", remove_script] + remove_args)


directory_path = '.'


class NetSpyDataCollector:

    def __init__(self) -> None:
        self.as_service = os.getenv('SEQAM_NET_SPY_AS_SERVICE', False)
        if self.as_service:
            # Define the Prometheus metrics
            self.up_data_size_mb_gauge = Gauge('up_data_size_mb', 'up_data_size_mb metric 1')
            self.up_avg_packet_size_gauge = Gauge('up_avg_packet_size', 'up_avg_packet_size metric 1')
            self.up_avg_packet_rate_gauge = Gauge('up_avg_packet_rate', 'up_avg_packet_rate metric 1')
            self.up_packet_count_gauge = Gauge('up_packet_count', 'up_packet_count metric 1')
            self.up_throughput_gauge = Gauge('up_throughput', 'up_throughput metric 1')
            self.up_utilization_gauge = Gauge('up_utilization', 'up_utilization metric 1')

            self.dn_data_size_mb_gauge = Gauge('dn_data_size_mb', 'dn_data_size_mb metric 1')
            self.dn_avg_packet_size_gauge = Gauge('dn_avg_packet_size', 'dn_avg_packet_size metric 1')
            self.dn_avg_packet_rate_gauge = Gauge('dn_avg_packet_rate', 'dn_avg_packet_rate metric 1')
            self.dn_packet_count_gauge = Gauge('dn_packet_count', 'dn_packet_count metric 1')
            self.dn_throughput_gauge = Gauge('dn_throughput', 'dn_throughput metric 1')
            self.dn_utilization_gauge = Gauge('dn_utilization', 'dn_utilization metric 1')

    async def run(self) -> None:
        if self.as_service:
            start_http_server(8000)
        seqam_api_host = os.getenv("API_HOST", "10.20.232.36")
        seqam_api_port = os.getenv("API_PORT", "8000")
        if seqam_api_host and seqam_api_port:
            ws_url = (
                f'ws://{seqam_api_host}:{seqam_api_port}/console/ws'
            )
            async with connect(ws_url) as websocket:
                await websocket.send(
                    Hello(
                        component_type=ComponentType.net_spy,
                        component_name=os.getenv('SEQAM_NET_SPY_NAME', "venv_lab")
                    ).model_dump_json()
                )
                while True:
                    await start_capture_pcapfile()
                    prepare_p_cap_files()
                    net_spy_metrics = NetSpyMetrics(
                        time=now_with_tz(),
                        name=None,
                        up=read_up_p_cap_files(),
                        dn=read_dn_p_cap_files(),
                    )
                    if self.as_service:
                        self.publish_prometheus_data(net_spy_metrics)
                    await websocket.send(
                        net_spy_metrics.model_dump_json()
                    )
                    remove_p_cap_files()
        else:
            while True:
                await start_capture_pcapfile()
                prepare_p_cap_files()
                net_spy_metrics = NetSpyMetrics(
                    time=now_with_tz(),
                    name=None,
                    up=read_up_p_cap_files(),
                    dn=read_dn_p_cap_files(),
                )
                if self.as_service:
                    self.publish_prometheus_data(net_spy_metrics)
                remove_p_cap_files()

    def publish_prometheus_data(self, net_spy_metrics: NetSpyMetrics) -> None:
        up = net_spy_metrics.up
        self.up_data_size_mb_gauge.set(up.data_size_mb)
        self.up_avg_packet_size_gauge.set(up.avg_packet_size)
        self.up_avg_packet_rate_gauge.set(up.avg_packet_rate)
        self.up_packet_count_gauge.set(up.packet_count)
        self.up_throughput_gauge.set(up.throughput)
        self.up_utilization_gauge.set(up.utilization)

        dn = net_spy_metrics.dn
        self.dn_data_size_mb_gauge.set(dn.data_size_mb)
        self.dn_avg_packet_size_gauge.set(dn.avg_packet_size)
        self.dn_avg_packet_rate_gauge.set(dn.avg_packet_rate)
        self.dn_packet_count_gauge.set(dn.packet_count)
        self.dn_throughput_gauge.set(dn.throughput)
        self.dn_utilization_gauge.set(dn.utilization)


if __name__ == "__main__":
    net_spy_collector = NetSpyDataCollector()
    asyncio.run(net_spy_collector.run())


