import socket
import pickle
import struct
import os
import sys 

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

print(sys.path)
import cv2
import torch
import torch.backends.cudnn as cudnn
from numpy import random
import scipy.special
import numpy as np
import torchvision.transforms as transforms
import PIL.Image as image

from lib.config import cfg
from lib.config import update_config
from lib.utils.utils import create_logger, select_device, time_synchronized
from lib.models import get_net
from lib.dataset import LoadImages, LoadStreams
from lib.core.general import non_max_suppression, scale_coords
from lib.utils import plot_one_box,show_seg_result
from lib.core.function import AverageMeter
from lib.core.postprocess import morphological_process, connect_lane
from tqdm import tqdm


from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
from opentelemetry.propagate import inject, extract
from opentelemetry.trace import (
    SpanKind,
    get_tracer_provider,
    set_tracer_provider,
)
from opentelemetry.sdk.metrics import MeterProvider
import opentelemetry.metrics as metrics
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from time import time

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



normalize = transforms.Normalize(
        mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]
    )


transform=transforms.Compose([
            transforms.ToTensor(),
            normalize,
        ])


class ImageServer:
    def __init__(self, host, port):
        self.initialize_detection_pipeline()
        self.host = host
        self.port = port

    def initialize_detection_pipeline(self):
        logger, _, _ = create_logger(
        cfg, cfg.LOG_DIR, 'demo')
        hardware = '0' if torch.cuda.is_available() else 'cpu'

        self.device = select_device(logger, hardware)
        # self.device = select_device(logger,'0')
        self.half = self.device.type != 'cpu'  # half precision only supported on CUDA

        # Load model
        self.model = get_net(cfg)
        checkpoint = torch.load('weights/End-to-end.pth', map_location=self.device)
        self.model.load_state_dict(checkpoint['state_dict'])
        self.model = self.model.to(self.device)
        if self.half:
            self.model.half()  # to FP16


        # Get names and colors
        self.names = self.model.module.names if hasattr(self.model, 'module') else self.model.names
        self.colors = [[random.randint(0, 255) for _ in range(3)] for _ in range(len(self.names))]

        # Run inference

        img = torch.zeros((1, 3, 640, 640), device=self.device)  # init img
        _ = self.model(img.half() if self.half else img) if self.device.type != 'cpu' else None  # run once
        self.model.eval()
        
    


    def detect_object(self, img):
        # with tracer.start_as_current_span('detect-object'):
        with tracer.start_as_current_span('resize-img'):
            img_det = img
            img = cv2.resize(img, (640, 384))

        with tracer.start_as_current_span('transform-send-resize-img-gpu'):
            img = transform(img).to(self.device)
            img = img.half() if self.half else img.float()  # uint8 to fp16/32
            if img.ndimension() == 3:
                img = img.unsqueeze(0)


        with tracer.start_as_current_span('detect-object-lane-segmentation'):
            # Inference
            with torch.no_grad():
                det_out, da_seg_out,ll_seg_out= self.model(img)
                torch.cuda.empty_cache()

        with tracer.start_as_current_span('post-process-img'):
            inf_out, _ = det_out

            # Apply NMS
            det_pred = non_max_suppression(inf_out, conf_thres=0.25, iou_thres=0.45, classes=None, agnostic=False)

            det=det_pred[0]

            _, _, height, width = img.shape
            pad_w = 0
            pad_h = 12
            ratio = 1.0

            da_predict = da_seg_out[:, :, pad_h:(height-pad_h),pad_w:(width-pad_w)]
            da_seg_mask = torch.nn.functional.interpolate(da_predict, scale_factor=int(1/ratio), mode='bilinear')
            _, da_seg_mask = torch.max(da_seg_mask, 1)
            da_seg_mask = da_seg_mask.int().squeeze().cpu().numpy()
            # da_seg_mask = morphological_process(da_seg_mask, kernel_size=7)

            
            ll_predict = ll_seg_out[:, :,pad_h:(height-pad_h),pad_w:(width-pad_w)]
            ll_seg_mask = torch.nn.functional.interpolate(ll_predict, scale_factor=int(1/ratio), mode='bilinear')
            _, ll_seg_mask = torch.max(ll_seg_mask, 1)
            ll_seg_mask = ll_seg_mask.int().squeeze().cpu().numpy()
            # Lane line post-processing
            #ll_seg_mask = morphological_process(ll_seg_mask, kernel_size=7, func_type=cv2.MORPH_OPEN)
            #ll_seg_mask = connect_lane(ll_seg_mask)

            img_det = show_seg_result(img_det, (da_seg_mask, ll_seg_mask), _, _, is_demo=True)

            if len(det):
                det[:,:4] = scale_coords(img.shape[2:],det[:,:4],img_det.shape).round()
                for *xyxy,conf,cls in reversed(det):
                    label_det_pred = f'{self.names[int(cls)]} {conf:.2f}'
                    plot_one_box(xyxy, img_det , label=label_det_pred, color=self.colors[int(cls)], line_thickness=2)
                
            return img_det
        



    
    def start_server(self):
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.bind((self.host, self.port))
        server_socket.listen(5)

        print("Server listening on {}:{}".format(self.host, self.port))

        while True:
            client_socket, _ = server_socket.accept()
            print("Client connected")

            try:
                while True:
                    # Receive the size of the incoming image data

                    data = client_socket.recv(1024)
                    client_socket.sendall('ok'.encode()) # send acknowledge
    
                    # Extract span context from received data
                    extracted_context = pickle.loads(data)

                    with tracer.start_as_current_span("server_request", context=extract(extracted_context)) as tt:
                        # print(tt.get_span_context())
                        with tracer.start_as_current_span('receive-frame'):
                            # Receive the size of the incoming image data
                            data = client_socket.recv(4)
                            if not data:
                                break
                            data_len = struct.unpack(">L", data)[0]
                        client_socket.sendall('ok'.encode()) # send acknowledge

                        with tracer.start_as_current_span('read-receive-frame'):
                            # Receive the serialized image data
                            data = b""
                            while len(data) < data_len:
                                packet = client_socket.recv(data_len - len(data))
                                if not packet:
                                    break
                                data += packet
                        client_socket.sendall('ok'.encode()) # send acknowledge

                        with tracer.start_as_current_span('deserialize-read-receive-frame'):
                            # Deserialize the image data
                            frame = pickle.loads(data)
                            # print('original frame', frame.shape)



                        with tracer.start_as_current_span('detect-object'):
                            processed_frame = self.detect_object(frame)
                        # processed_frame = frame
                        

                        with tracer.start_as_current_span('resize-detect-object-img'):
                            resized_processed_frame = cv2.resize(processed_frame, (640, 384))
                        # print('processed frame', processed_frame.shape)

                        with tracer.start_as_current_span('serialize-resize-detect-object-img'):
                            processed_data = pickle.dumps(resized_processed_frame)

                        with tracer.start_as_current_span('start-sending-process'):
                            # Echo back the received image
                            client_socket.sendall(struct.pack(">L", len(processed_data)))
                            client_socket.recv(4) # ackowledge
                        with tracer.start_as_current_span('sending-processed-img'):
                            client_socket.sendall(processed_data)
                            client_socket.recv(4) # ackowledge
                    
            except Exception as e:
                print("Error:", e)

            client_socket.close()

def main():
    hostname = socket.gethostname()
    ipv4_address = "127.0.0.1"
    server = ImageServer(ipv4_address, 9998)  # Specify your server's host and port
    server.start_server()

if __name__ == "__main__":
    main()
