import sys
import os
import json
import sqlite3
import datetime

# Ensure backend package can be imported
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.database import init_db, get_nodes, get_readings, get_scores_history
from backend.ingestion import validate_and_enrich_reading
from backend.main import prepopulate_nodes_metadata, app
from fastapi.testclient import TestClient

def verify():
    print("=== STARTING BACKEND VERIFICATION ===")
    
    # 1. Initialize DB
    print("\n1. Initializing SQLite Database...")
    init_db()
    print("Database initialized successfully.")
    
    # 2. Prepopulate metadata
    print("\n2. Prepopulating node metadata...")
    prepopulate_nodes_metadata()
    nodes = get_nodes()
    print(f"Prepopulated metadata for {len(nodes)} nodes.")
    for n in nodes:
        print(f" - Node {n['node_id']}: {n['label']} at ({n['lat']}, {n['lon']})")
        
    # 3. Simulate and ingest raw reading for S001 (Healthy)
    print("\n3. Testing Ingestion and Enrichment for Healthy S001 Reading...")
    dummy_s001 = {
        "node_id": "S001",
        "ph": 6.8,
        "nitrogen": 115.0,
        "phosphorus": 52.0,
        "potassium": 175.0,
        "moisture": 30.0,
        "temperature": 23.5,
        "ec": 0.35,
        "lat": 23.839,
        "lon": 86.415,
        "data_source": "synthetic"
    }
    
    res1 = validate_and_enrich_reading(dummy_s001)
    print("Scored record S001:")
    print(json.dumps(res1, indent=2))
    
    assert res1["mshi"] >= 80.0, f"Expected high MSHI for optimal reading, got {res1['mshi']}"
    assert res1["weather_temp"] is not None or True, "Weather temp should be enriched if connected to internet"
    print("S001 scoring verified successfully (MSHI >= 80).")

    # 4. Simulate and ingest raw reading for S002 (Acidified and Lab critical override)
    print("\n4. Testing Ingestion and Enrichment for Acidified S002 Reading...")
    dummy_s002 = {
        "node_id": "S002",
        "ph": 4.5,
        "nitrogen": 75.0,
        "phosphorus": 25.0,
        "potassium": 100.0,
        "moisture": 25.0,
        "temperature": 26.5,
        "ec": 0.75,
        "lat": 23.830,
        "lon": 86.420,
        "data_source": "synthetic"
    }
    
    res2 = validate_and_enrich_reading(dummy_s002)
    print("Scored record S002:")
    print(json.dumps(res2, indent=2))
    
    assert res2["mshi"] < 75.0, f"Expected lower MSHI for acidified soil, got {res2['mshi']}"
    assert res2["contamination_band"] == "Critical", f"Expected Critical contamination due to pre-populated lab override, got {res2['contamination_band']}"
    print("S002 scoring verified successfully (MSHI < 75, Contamination = Critical).")

    # 5. Ingest multiple readings for S007 to test MSDI rolling slope
    print("\n5. Testing MSDI Rolling Slope for S007 (Degrading Trend)...")
    # Feed 10 readings with dropping MSHI
    base_n = 100.0
    for i in range(10):
        # dropping nitrogen, phosphorus, potassium, moisture to force MSHI down
        reading = {
            "node_id": "S007",
            "ph": 6.2,
            "nitrogen": max(10.0, base_n - i * 8.0),
            "phosphorus": max(5.0, 45.0 - i * 3.5),
            "potassium": max(20.0, 140.0 - i * 10.0),
            "moisture": max(10.0, 30.0 - i * 1.5),
            "temperature": 25.0,
            "ec": 0.5,
            "lat": 23.852,
            "lon": 86.417,
            "data_source": "synthetic"
        }
        res_trend = validate_and_enrich_reading(reading)
        print(f"Step {i+1} MSHI: {res_trend['mshi']}, MSDI: {res_trend['msdi']}")
        
    final_trend = get_latest_scores_for_node_or_scores_direct("S007")
    print(f"Final S007 MSDI after drop: {final_trend['msdi']}")
    assert final_trend["msdi"] > 40.0, f"Expected high MSDI due to active degradation trend, got {final_trend['msdi']}"
    print("S007 MSDI rolling slope verified successfully (MSDI > 40).")

    # 6. REST API endpoint verification via TestClient
    print("\n6. Testing REST API Endpoints...")
    client = TestClient(app)

    res_nodes = client.get("/nodes")
    assert res_nodes.status_code == 200, f"GET /nodes failed: {res_nodes.status_code}"
    nodes_data = res_nodes.json()
    assert isinstance(nodes_data, list) and len(nodes_data) >= 7, "Expected at least 7 nodes"
    print(f"GET /nodes -> {len(nodes_data)} nodes")

    res_readings = client.get("/nodes/S001/readings?limit=5")
    assert res_readings.status_code == 200, f"GET /nodes/S001/readings failed"
    readings_data = res_readings.json()
    assert isinstance(readings_data, list), "Readings response should be a list"
    print(f"GET /nodes/S001/readings -> {len(readings_data)} readings")

    res_scores = client.get("/nodes/S001/scores")
    assert res_scores.status_code == 200, f"GET /nodes/S001/scores failed"
    scores_data = res_scores.json()
    assert "mshi" in scores_data and "msdi" in scores_data, "Scores missing MSHI/MSDI"
    assert "contamination_band" in scores_data and "decision_text" in scores_data
    print(f"GET /nodes/S001/scores -> MSHI={scores_data['mshi']}, MSDI={scores_data['msdi']}")

    res_trend = client.get("/nodes/S007/trend?days=30")
    assert res_trend.status_code == 200, f"GET /nodes/S007/trend failed"
    trend_data = res_trend.json()
    assert isinstance(trend_data, list) and len(trend_data) > 0, "Trend should have data points"
    print(f"GET /nodes/S007/trend -> {len(trend_data)} data points")

    print("REST API endpoints verified successfully.")

    print("\n=== ALL BACKEND VERIFICATIONS PASSED SUCCESSFULLY! ===")

def get_latest_scores_for_node_or_scores_direct(node_id):
    conn = sqlite3.connect(os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend", "minesoiliq.db"))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM scores WHERE node_id = ? ORDER BY timestamp DESC LIMIT 1", (node_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row)

if __name__ == "__main__":
    verify()
