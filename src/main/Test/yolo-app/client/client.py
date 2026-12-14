import cv2
import socket
import pickle
import struct
import time
import os
from opentelemetry import trace
from opentelemetry.propagate import inject, extract
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator


from opentelemetry.sdk.metrics import MeterProvider
import opentelemetry.metrics as metrics
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader

from opentelemetry.metrics import (
    CallbackOptions,
    Observation,
    get_meter_provider,
    set_meter_provider,
)
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import (
    OTLPMetricExporter,
)

from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.trace import (
    SpanKind,
    get_tracer_provider,
    set_tracer_provider,
)


import requests

set_tracer_provider(
TracerProvider(
        resource=Resource.create({SERVICE_NAME: "otlp-yolo"})
    )
)
tracer = get_tracer_provider().get_tracer(__name__)

otlp_exporter = OTLPSpanExporter(endpoint="http://localhost:4319", insecure=True)

span_processor = BatchSpanProcessor(otlp_exporter)

trace.get_tracer_provider().add_span_processor(span_processor)

exporter = OTLPMetricExporter(insecure=True)
reader = PeriodicExportingMetricReader(exporter)
provider = MeterProvider(metric_readers=[reader])



trace.set_tracer_provider(
TracerProvider(
        resource=Resource.create({SERVICE_NAME: "otlp-yolo"})
    )
)
tracer = trace.get_tracer_provider().get_tracer(__name__)


def get_edge_ip():
    edge_navigator_url = "http://127.0.0.1:5000/get_ip"  # Replace this with the actual URL of your edge navigator
    try:
        response = requests.get(edge_navigator_url)
        if response.status_code == 200:
            ip_address = response.text
            print("Received IP address:", ip_address)
        else:
            print("Failed to get IP address. Status code:", response.status_code)
    except requests.RequestException as e:
        print("Error occurred:", e)
    print("got the ip ", ip_address)
    return ip_address    


# jaeger_ip = os.getenv('JAEGER_IP')

# # create a JaegerExporter
# jaeger_exporter = JaegerExporter(
#     # configure agent
#     agent_host_name=jaeger_ip,
#     agent_port=6831,
#     # optional: configure also collector
#     # collector_endpoint='http://localhost:14268/api/traces?format=jaeger.thrift',
#     # username=xxxx, # optional
#     # password=xxxx, # optional
#     max_tag_value_length=250000, # optional
#     udp_split_oversized_batches=True
# )

# Create a BatchSpanProcessor and add the exporter to it
# span_processor = BatchSpanProcessor(jaeger_exporter)

# add to the tracer
# trace.get_tracer_provider().add_span_processor(span_processor)

# trace.get_tracer_provider().add_span_processor(
#     BatchSpanProcessor(jaeger_exporter, max_queue_size=250000)
# )
set_meter_provider(provider)

meter = get_meter_provider().get_meter("getting-starteds", "0.1.2")
# latency
client_request_latency = meter.create_counter("client_request_latency")
client_wait_latency = meter.create_counter("client_wait_latency")
client_response_latency = meter.create_counter("client_response_latency")
client_total_latency = meter.create_counter("client_total_latency")
client_request_latency.add(0.0)
client_wait_latency.add(0.0)
client_response_latency.add(0.0)
client_total_latency.add(0.0)


class VideoStreamer:
    def __init__(self, video_path, server_ip, server_port):
        self.video_path = video_path
        self.server_ip = server_ip
        self.server_port = server_port
        self.show_window = False

    def send_frames_to_tcp_server(self):
        # Initialize variables for FPS calculation
        start_time = time.time()
        frame_count = 0
        cap = cv2.VideoCapture(self.video_path)
        if not cap.isOpened():
            print("Error opening video file")
            return
        
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        print('server ip is {}, port is {}'.format(self.server_ip, self.server_port))
        client_socket.connect((self.server_ip, self.server_port))

        while True:
            with tracer.start_as_current_span('client_request'):
                # Send tracer id
                headers = {}
                inject(headers)
                with tracer.start_as_current_span('read-frame'):
                    ret, frame = cap.read()
                    if not ret:
                        break
                
                with tracer.start_as_current_span('serialize-frame'):
                    # Serialize the frame
                    data = pickle.dumps(frame)
                
                with tracer.start_as_current_span('send-tracer-id'):
                    
                    tracer_context = pickle.dumps(headers)
                    # client_socket.sendall(struct.pack(">L", len(tracer_context)))
                    client_socket.sendall(tracer_context)
                    client_socket.recv(4) # ackowledge
                    

                    with tracer.start_as_current_span('send-serialize-frame'):
                        # Send the size of the serialized frame
                        client_socket.sendall(struct.pack(">L", len(data)))
                        client_socket.recv(4) # ackowledge
                        # Send the serialized frame itself
                        client_socket.sendall(data)
                        client_socket.recv(4) # ackowledge

                    request_latency_start = time.time()
                    request_latency = request_latency_start - start_time
                    client_request_latency.add(request_latency)
                    print("client request {}".format(request_latency))

                    with tracer.start_as_current_span('wait-for-receive-frame'):
                        # Receive the size of the echoed image
                        data = client_socket.recv(4)
                        client_socket.sendall('ok'.encode()) # send acknowledge
                        data_len = struct.unpack(">L", data)[0]

                    request_latency_stop = time.time()
                    wait_latency = request_latency_stop - request_latency_start
                    client_wait_latency.add(wait_latency)
                    print("wait latency {}".format(wait_latency))

                    with tracer.start_as_current_span('receive-frame'):
                        # Receive the echoed image
                        data = b""
                        while len(data) < data_len:
                            packet = client_socket.recv(data_len - len(data))
                            if not packet:
                                break
                            data += packet
                        client_socket.sendall('ok'.encode()) # send acknowledge

                    with tracer.start_as_current_span('deserialize-receive-frame'):
                        # Deserialize the echoed image
                        echoed_frame = pickle.loads(data)
                    
                    response_latency = time.time() - request_latency_stop
                    client_response_latency.add(response_latency)
                    print("response latency {}".format(response_latency))
            
            # Calculate FPS
            frame_count += 1
            elapsed_time = time.time() - start_time
            fps = frame_count / elapsed_time
            client_total_latency.add(elapsed_time)

            # Overlay FPS onto the frame
            print('fps ', fps)


            if self.show_window:
            # Display the echoed image (optional)
                cv2.putText(echoed_frame, f"FPS: {fps:.2f}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.imshow('Echoed Image', echoed_frame)
                cv2.waitKey(1)

        cap.release()
        client_socket.close()

def main():
    video_path = "driving_-_800 (360p).mp4"  # Specify the path to your video file
    server_ip =  "127.0.0.1" # ip_addr  # Specify the IP address of your TCP server
    server_port = 9998  # Specify the port number of your TCP server

    video_streamer = VideoStreamer(video_path, server_ip, server_port)
    video_streamer.send_frames_to_tcp_server()

if __name__ == "__main__":
    main()
