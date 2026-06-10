import requests
import datetime
import logging
from backend.database import save_reading, save_score, get_scores_history, get_latest_lab_result
from backend.scoring.mshi import calculate_mshi
from backend.scoring.msdi import calculate_msdi
from backend.scoring.contamination import determine_contamination_risk
from backend.scoring.decisions import get_decision_recommendation

logger = logging.getLogger(__name__)

def validate_and_enrich_reading(reading_raw):
    """
    Validates payload from MQTT, queries Open-Meteo for weather,
    runs the scoring pipeline, saves reading and scores to DB.
    
    reading_raw format:
    {
        "node_id": "R001",
        "timestamp": "2026-06-05T12:00:00Z",
        "ph": 6.2,
        "nitrogen": 45.2,
        "phosphorus": 18.1,
        "potassium": 120.4,
        "moisture": 35.5,
        "temperature": 24.1,
        "ec": 0.8,
        "lat": 23.834,
        "lon": 86.412,
        "data_source": "plboard"
    }
    """
    try:
        # 1. Validation
        node_id = reading_raw.get("node_id")
        timestamp = reading_raw.get("timestamp") or datetime.datetime.utcnow().isoformat() + "Z"
        lat = float(reading_raw["lat"])
        lon = float(reading_raw["lon"])
        
        # Range checks
        ph = float(reading_raw["ph"])
        if not (0.0 <= ph <= 14.0): raise ValueError(f"pH out of bounds: {ph}")
        
        nitrogen = float(reading_raw["nitrogen"])
        phosphorus = float(reading_raw["phosphorus"])
        potassium = float(reading_raw["potassium"])
        if any(val < 0 for val in [nitrogen, phosphorus, potassium]):
            raise ValueError("NPK values cannot be negative")
            
        moisture = float(reading_raw["moisture"])
        if not (0.0 <= moisture <= 100.0): raise ValueError(f"Moisture out of bounds: {moisture}")
        
        temp = float(reading_raw["temperature"])
        if not (-50.0 <= temp <= 100.0): raise ValueError(f"Temperature out of bounds: {temp}")
        
        ec = float(reading_raw["ec"])
        if ec < 0.0: raise ValueError(f"EC cannot be negative: {ec}")
        
        data_source = reading_raw.get("data_source", "plboard")
        
    except (KeyError, ValueError, TypeError) as e:
        logger.error(f"Schema validation failed: {e}")
        raise ValueError(f"Payload validation failed: {e}")

    # 2. Weather enrichment via Open-Meteo
    weather_temp = None
    weather_rain = None
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,precipitation"
        # 3 seconds timeout to avoid hanging the ingestion pipeline
        response = requests.get(url, timeout=3.0)
        if response.status_code == 200:
            data = response.json()
            current = data.get("current", {})
            weather_temp = current.get("temperature_2m")
            weather_rain = current.get("precipitation")
            logger.info(f"Open-Meteo weather enriched for lat={lat}, lon={lon}: temp={weather_temp}, rain={weather_rain}")
        else:
            logger.warning(f"Open-Meteo returned status {response.status_code}")
    except Exception as e:
        logger.warning(f"Failed to fetch weather from Open-Meteo: {e}")

    # Construct validated reading dict
    reading_record = {
        "node_id": node_id,
        "timestamp": timestamp,
        "ph": ph,
        "nitrogen": nitrogen,
        "phosphorus": phosphorus,
        "potassium": potassium,
        "moisture": moisture,
        "temperature": temp,
        "ec": ec,
        "lat": lat,
        "lon": lon,
        "data_source": data_source,
        "weather_temp": weather_temp,
        "weather_rain": weather_rain
    }

    # Save raw reading to database to get reading_id
    reading_id = save_reading(reading_record)
    
    # 3. Scoring Pipeline
    # A. Calculate MSHI
    mshi = calculate_mshi(reading_record)
    
    # B. Calculate MSDI (Fetch previous MSHI scores, max last 29, to add new one for linregress)
    history = get_scores_history(node_id, limit=29)
    mshi_history = [row["mshi"] for row in history] + [mshi]
    msdi = calculate_msdi(mshi_history)
    
    # C. Fetch latest Lab Result to evaluate contamination
    latest_lab = get_latest_lab_result(node_id)
    contamination_band = determine_contamination_risk(ec, latest_lab)
    
    # D. Decision recommendations
    decision_text = get_decision_recommendation(reading_record, mshi, msdi, contamination_band)
    
    # Save score record
    score_record = {
        "reading_id": reading_id,
        "node_id": node_id,
        "timestamp": timestamp,
        "mshi": mshi,
        "msdi": msdi,
        "contamination_band": contamination_band,
        "decision_text": decision_text
    }
    save_score(score_record)
    
    # Return enriched score record combined with reading metadata for websocket broadcast
    return {
        "id": reading_id,
        "node_id": node_id,
        "timestamp": timestamp,
        "ph": ph,
        "nitrogen": nitrogen,
        "phosphorus": phosphorus,
        "potassium": potassium,
        "moisture": moisture,
        "temperature": temp,
        "ec": ec,
        "lat": lat,
        "lon": lon,
        "data_source": data_source,
        "weather_temp": weather_temp,
        "weather_rain": weather_rain,
        "mshi": mshi,
        "msdi": msdi,
        "contamination_band": contamination_band,
        "decision_text": decision_text
    }
