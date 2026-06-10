import asyncio
import logging
import datetime
from typing import List
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from backend.database import (
    init_db, save_node_meta, save_lab_result, get_nodes, 
    get_readings, get_scores_history, get_latest_scores_for_node
)
from backend.mqtt_subscriber import MQTTSubscriber
from backend.synthetic_generator import SyntheticGenerator
from pydantic import BaseModel

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("backend.main")

app = FastAPI(title="MineSoilIQ POC Backend", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket client connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"WebSocket client disconnected. Total connections: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Failed to send WebSocket message: {e}")
                # We will clean up broken connections during traversal if they fail,
                # but FastAPI disconnects usually handle this.
                pass

manager = ConnectionManager()

# Background task instances
mqtt_sub = None
synth_gen = None

# Callback for MQTT subscriber to push updates via WebSockets
def handle_live_reading(scored_record):
    # Running in a paho-mqtt background thread, so we need to bridge to the main event loop
    loop = asyncio.get_event_loop()
    if loop.is_running():
        asyncio.run_coroutine_threadsafe(manager.broadcast(scored_record), loop)
    else:
        logger.warning("Event loop is not running. WebSocket broadcast skipped.")

@app.on_event("startup")
def startup_event():
    global mqtt_sub, synth_gen
    
    # 1. Initialize SQLite Database
    init_db()
    logger.info("Database initialized.")

    # 2. Pre-populate default Node Metadata & Lab Results
    prepopulate_nodes_metadata()
    logger.info("Pre-populated node metadata.")

    # 3. Start MQTT Subscriber
    mqtt_sub = MQTTSubscriber()
    mqtt_sub.register_callback(handle_live_reading)
    mqtt_sub.start()

    # 4. Start Synthetic Generator
    # Generate readings every 10 seconds for snappy UI updates in the demo
    synth_gen = SyntheticGenerator(interval=10)
    synth_gen.start()

@app.on_event("shutdown")
def shutdown_event():
    global mqtt_sub, synth_gen
    if synth_gen:
        synth_gen.stop()
    if mqtt_sub:
        mqtt_sub.stop()

# Helper function to prepopulate metadata
def prepopulate_nodes_metadata():
    # Prepopulate metadata matching synthetic node coordinator
    center_lat = 23.834
    center_lon = 86.412
    nodes = [
        ("S001", "Zone A - Reclamation Area", center_lat + 0.005, center_lon + 0.003, "synthetic"),
        ("S002", "Zone B - Tailings Adjacent", center_lat - 0.004, center_lon + 0.008, "synthetic"),
        ("S003", "Zone C - Waste Dump South", center_lat + 0.012, center_lon - 0.006, "synthetic"),
        ("S004", "Zone D - Overburden Pile", center_lat - 0.008, center_lon - 0.011, "synthetic"),
        ("S005", "Zone E - Unrehabilitated Open-Cast", center_lat + 0.002, center_lon - 0.015, "synthetic"),
        ("S006", "Zone F - Lowland Runoff Basin", center_lat - 0.015, center_lon + 0.015, "synthetic"),
        ("S007", "Zone G - Active Mining Boundary", center_lat + 0.018, center_lon + 0.005, "synthetic"),
    ]
    now_str = datetime.datetime.utcnow().isoformat() + "Z"
    for node_id, label, lat, lon, source in nodes:
        save_node_meta(node_id, label, lat, lon, source, now_str)
        
    # Pre-populate some historical lab reports to make contamination visible
    # Node S003 has heavy metal content (180 mg/kg -> High risk)
    save_lab_result("S003", "2026-05-15T12:00:00Z", 180.0, 1.2, "High")
    # Node S002 has an override Critical risk
    save_lab_result("S002", "2026-05-20T12:00:00Z", 240.0, 0.8, "Critical")
    # Node S001 is clean
    save_lab_result("S001", "2026-05-20T12:00:00Z", 12.0, 3.4, "Low")


# HTTP APIs
@app.get("/nodes")
def get_all_nodes():
    """Retrieve all nodes with latest calculated scores."""
    try:
        return get_nodes()
    except Exception as e:
        logger.error(f"Error fetching nodes: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/nodes/{node_id}/readings")
def get_node_readings(
    node_id: str, 
    limit: int = Query(100, ge=1, le=1000), 
    offset: int = Query(0, ge=0)
):
    """Retrieve paginated raw readings for a specific node."""
    try:
        return get_readings(node_id, limit, offset)
    except Exception as e:
        logger.error(f"Error fetching readings: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/nodes/{node_id}/scores")
def get_node_scores_detail(node_id: str):
    """Retrieve the latest score and detailed parameters for a node."""
    try:
        score = get_latest_scores_for_node(node_id)
        if not score:
            raise HTTPException(status_code=404, detail="No scores found for this node yet.")
        return score
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching score details: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/nodes/{node_id}/trend")
def get_node_trend_history(node_id: str, days: int = Query(30, ge=7, le=365)):
    """Retrieve historical time-series scores for trends rendering (default last 100 entries)."""
    try:
        return get_scores_history(node_id, limit=days)
    except Exception as e:
        logger.error(f"Error fetching trend history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class LabResultInput(BaseModel):
    heavy_metal_mg_kg: float
    soc_percent: float
    risk_override: str  # Low, Moderate, High, Critical

@app.post("/nodes/{node_id}/lab")
def upload_lab_result(node_id: str, data: LabResultInput):
    """Submit a laboratory report for a node to adjust contamination risk overrides."""
    try:
        now_str = datetime.datetime.utcnow().isoformat() + "Z"
        save_lab_result(
            node_id=node_id,
            sample_date=now_str,
            heavy_metal=data.heavy_metal_mg_kg,
            soc=data.soc_percent,
            risk_override=data.risk_override
        )
        logger.info(f"Manual lab result uploaded for node {node_id}: {data}")
        return {"status": "success", "message": "Lab result saved successfully."}
    except Exception as e:
        logger.error(f"Error uploading lab result: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# WebSocket endpoint
@app.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive, listen for any messages (none expected)
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)
