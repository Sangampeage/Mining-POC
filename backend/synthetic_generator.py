import time
import json
import random
import logging
import threading
import datetime
import numpy as np
import paho.mqtt.client as mqtt

logger = logging.getLogger(__name__)

# MQTT settings
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883

class SyntheticGenerator:
    def __init__(self, broker=MQTT_BROKER, port=MQTT_PORT, interval=15):
        self.broker = broker
        self.port = port
        self.interval = interval  # in seconds
        self.running = False
        self.thread = None
        self.client = mqtt.Client()
        
        # Center coordinate (Jharkhand mining area, India)
        self.center_lat = 12.9784
        self.center_lon = 77.6408
        
        # Define 7 synthetic nodes with baselines and coordinates
        self.nodes_config = {
            "S001": {
                "label": "Zone A - Reclamation Area",
                "lat": self.center_lat + 0.005,
                "lon": self.center_lon + 0.003,
                "baselines": {"ph": 6.8, "nitrogen": 120.0, "phosphorus": 55.0, "potassium": 180.0, "moisture": 32.0, "temperature": 24.0, "ec": 0.4},
                "trend": 0.0 # stable
            },
            "S002": {
                "label": "Zone B - Tailings Adjacent",
                "lat": self.center_lat - 0.004,
                "lon": self.center_lon + 0.008,
                "baselines": {"ph": 4.6, "nitrogen": 80.0, "phosphorus": 30.0, "potassium": 110.0, "moisture": 26.0, "temperature": 27.0, "ec": 0.8},
                "trend": 0.0 # stable but poor
            },
            "S003": {
                "label": "Zone C - Waste Dump South",
                "lat": self.center_lat + 0.012,
                "lon": self.center_lon - 0.006,
                "baselines": {"ph": 6.5, "nitrogen": 95.0, "phosphorus": 40.0, "potassium": 130.0, "moisture": 24.0, "temperature": 26.0, "ec": 3.4},
                "trend": 0.0 # saline
            },
            "S004": {
                "label": "Zone D - Overburden Pile",
                "lat": self.center_lat - 0.008,
                "lon": self.center_lon - 0.011,
                "baselines": {"ph": 6.0, "nitrogen": 22.0, "phosphorus": 8.0, "potassium": 35.0, "moisture": 18.0, "temperature": 29.0, "ec": 0.3},
                "trend": 0.0 # nutrient depleted
            },
            "S005": {
                "label": "Zone E - Unrehabilitated Open-Cast",
                "lat": self.center_lat + 0.002,
                "lon": self.center_lon - 0.015,
                "baselines": {"ph": 6.7, "nitrogen": 105.0, "phosphorus": 50.0, "potassium": 150.0, "moisture": 8.5, "temperature": 34.0, "ec": 0.5},
                "trend": 0.0 # critical dry
            },
            "S006": {
                "label": "Zone F - Lowland Runoff Basin",
                "lat": self.center_lat - 0.015,
                "lon": self.center_lon + 0.015,
                "baselines": {"ph": 5.8, "nitrogen": 75.0, "phosphorus": 28.0, "potassium": 95.0, "moisture": 84.0, "temperature": 18.0, "ec": 0.6},
                "trend": 0.0 # waterlogged
            },
            "S007": {
                "label": "Zone G - Active Mining Boundary",
                "lat": self.center_lat + 0.018,
                "lon": self.center_lon + 0.005,
                # Start reasonable but degrade rapidly
                "baselines": {"ph": 6.2, "nitrogen": 90.0, "phosphorus": 45.0, "potassium": 140.0, "moisture": 30.0, "temperature": 25.0, "ec": 0.5},
                "trend": -0.8 # degrading trend factor
            }
        }
        self.ticks = 0

    def generate_and_publish(self):
        self.ticks += 1
        for node_id, config in self.nodes_config.items():
            baseline = config["baselines"]
            trend_factor = config["trend"] * self.ticks * 0.02
            
            # Apply trend factor to reduce nutrients and increase acidity (ph drop)
            ph = max(3.0, min(11.0, baseline["ph"] + (config["trend"] * self.ticks * 0.01) + np.random.normal(0, 0.05)))
            nitrogen = max(5.0, baseline["nitrogen"] + (trend_factor * 1.5) + np.random.normal(0, 2.0))
            phosphorus = max(2.0, baseline["phosphorus"] + (trend_factor * 0.6) + np.random.normal(0, 1.0))
            potassium = max(10.0, baseline["potassium"] + (trend_factor * 2.0) + np.random.normal(0, 3.0))
            moisture = max(2.0, min(98.0, baseline["moisture"] + (trend_factor * 0.2) + np.random.normal(0, 1.5)))
            temperature = baseline["temperature"] + np.random.normal(0, 0.5)
            ec = max(0.1, baseline["ec"] - (trend_factor * 0.05) + np.random.normal(0, 0.1))

            payload = {
                "node_id": node_id,
                "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
                "ph": round(float(ph), 2),
                "nitrogen": round(float(nitrogen), 1),
                "phosphorus": round(float(phosphorus), 1),
                "potassium": round(float(potassium), 1),
                "moisture": round(float(moisture), 1),
                "temperature": round(float(temperature), 1),
                "ec": round(float(ec), 2),
                "lat": config["lat"],
                "lon": config["lon"],
                "data_source": "synthetic"
            }

            topic = f"nodes/{node_id}/reading"
            try:
                self.client.publish(topic, json.dumps(payload), qos=1)
                logger.info(f"Published synthetic reading for {node_id} to {topic}")
            except Exception as e:
                logger.error(f"Failed to publish synthetic payload: {e}")

    def loop(self):
        try:
            self.client.connect(self.broker, self.port, keepalive=60)
            logger.info("Synthetic Generator connected to MQTT broker.")
        except Exception as e:
            logger.error(f"Synthetic Generator failed to connect: {e}")
            return

        while self.running:
            self.generate_and_publish()
            time.sleep(self.interval)

    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self.loop, daemon=True)
            self.thread.start()
            logger.info("Synthetic Node Generator started.")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
            logger.info("Synthetic Node Generator stopped.")
