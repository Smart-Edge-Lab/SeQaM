import json
import random
import time
import os
import paho.mqtt.client as mqtt

def generate_payload():
    return {
        "Latency": random.uniform(10, 100),
        "Handovers": random.randint(0, 5),
        "Retransmissions": random.randint(0, 20),
        "number_of_connected_users": random.randint(1, 100),
        "RSRP": random.uniform(-120, -70),
        "SINR": random.uniform(-10, 30),
        "RSRQ": random.uniform(-20, -3)
    }

def main():
    broker = os.getenv("MQTT_BROKER", "localhost")
    port = int(os.getenv("MQTT_PORT", 1883))
    topic = os.getenv("MQTT_TOPIC", "test/measures")
    interval = float(os.getenv("PUBLISH_INTERVAL", 1.0))

    client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
    
    try:
        client.connect(broker, port, 60)
        print(f"Connected to {broker}:{port}")
    except Exception as e:
        print(f"Failed to connect: {e}")
        return

    client.loop_start()

    try:
        while True:
            payload = generate_payload()
            client.publish(topic, json.dumps(payload))
            print(f"Published to {topic}: {payload}")
            time.sleep(interval)
    except KeyboardInterrupt:
        print("Stopping...")
    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
