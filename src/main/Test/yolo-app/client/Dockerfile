FROM python:3.10

WORKDIR /app

COPY . .

RUN apt-get update && \
    apt-get install -y libgl1-mesa-glx libglib2.0-0 vim

RUN pip3 install --no-cache-dir -r requirements.txt


EXPOSE 9998

CMD ["python3", "client.py"]