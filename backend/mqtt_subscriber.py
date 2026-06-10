import json
import logging
import paho.mqtt.client as mqtt
from backend.ingestion import validate_and_enrich_reading
from backend.database import get_nodes, save_node_meta
import datetime

logger = logging.getLogger(__name__)

# MQTT settings
MQTT_BROKER = "broker.hivemq.com"  # Public free broker for POC
MQTT_PORT = 1883
MQTT_TOPIC = "nodes/+/reading"

class MQTTSubscriber:
    def __init__(self, broker=MQTT_BROKER, port=MQTT_PORT, topic=MQTT_TOPIC):
        self.broker = broker
        self.port = port
        self.topic = topic
        self.client = mqtt.Client()
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.callbacks = []
        self.known_nodes = set()

    def register_callback(self, callback):
        self.callbacks.append(callback)

    def load_known_nodes(self):
        try:
            nodes = get_nodes()
            self.known_nodes = {n["node_id"] for n in nodes}
        except Exception as e:
            logger.error(f"Failed to load known nodes from DB: {e}")

    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            logger.info(f"Connected to MQTT broker at {self.broker}:{self.port}")
            client.subscribe(self.topic, qos=1)
            logger.info(f"Subscribed to topic: {self.topic}")
        else:
            logger.error(f"Failed to connect to MQTT broker, return code {rc}")

    def on_message(self, client, userdata, msg):
        try:
            payload_str = msg.payload.decode("utf-8")
            logger.info(f"Received MQTT message on {msg.topic}: {payload_str}")
            
            payload = json.loads(payload_str)
            
            # Enrich and run through scoring
            enriched_record = validate_and_enrich_reading(payload)
            
            # Auto-register node if new
            node_id = enriched_record["node_id"]
            if node_id not in self.known_nodes:
                self.load_known_nodes() # double check from DB
                if node_id not in self.known_nodes:
                    # Save metadata
                    save_node_meta(
                        node_id=node_id,
                        label=f"Node {node_id}",
                        lat=enriched_record["lat"],
                        lon=enriched_record["lon"],
                        data_source=enriched_record["data_source"],
                        created_at=datetime.datetime.utcnow().isoformat() + "Z"
                    )
                    self.known_nodes.add(node_id)
                    logger.info(f"Auto-registered new node: {node_id}")

            # Fire callbacks for live websocket broadcast
            for cb in self.callbacks:
                try:
                    cb(enriched_record)
                except Exception as ex:
                    logger.error(f"Error in MQTT subscriber callback: {ex}")

        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")

    def start(self):
        self.load_known_nodes()
        try:
            self.client.connect(self.broker, self.port, keepalive=60)
            # loop_start runs a background thread for MQTT network traffic
            self.client.loop_start()
            logger.info("MQTT loop started successfully.")
        except Exception as e:
            logger.error(f"Could not connect to MQTT broker: {e}")

    def stop(self):
        self.client.loop_stop()
        self.client.disconnect()
        logger.info("MQTT subscriber stopped.")
