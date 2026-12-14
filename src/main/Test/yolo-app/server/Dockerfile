FROM ubuntu:22.04

WORKDIR /app

COPY . .

RUN apt-get update && \
    apt-get install -y libgl1-mesa-glx libglib2.0-0 vim iputils-ping

RUN apt install python3-pip -y

RUN pip3 install --no-cache-dir -r requirements.txt


EXPOSE 9998

CMD ["python3", "server.py"]
