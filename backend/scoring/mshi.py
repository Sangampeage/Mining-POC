def normalize_ph(ph):
    if ph is None:
        return 0.5
    # Optimal: 6.0 - 7.5
    if 6.0 <= ph <= 7.5:
        return 1.0
    if ph < 4.0 or ph > 9.0:
        return 0.0
    if 4.0 <= ph < 6.0:
        return (ph - 4.0) / 2.0
    # 7.5 < ph <= 9.0
    return (9.0 - ph) / 1.5

def normalize_nitrogen(n):
    if n is None:
        return 0.5
    # Optimal: >= 100 mg/kg
    if n >= 100.0:
        return 1.0
    return max(0.0, n / 100.0)

def normalize_phosphorus(p):
    if p is None:
        return 0.5
    # Optimal: >= 50 mg/kg
    if p >= 50.0:
        return 1.0
    return max(0.0, p / 50.0)

def normalize_potassium(k):
    if k is None:
        return 0.5
    # Optimal: >= 150 mg/kg
    if k >= 150.0:
        return 1.0
    return max(0.0, k / 150.0)

def normalize_moisture(moisture):
    if moisture is None:
        return 0.5
    # Optimal: 20% - 50%
    # Too dry (<10% -> 0.1), Too wet (>80% -> 0.2)
    if 20.0 <= moisture <= 50.0:
        return 1.0
    if moisture < 10.0:
        return 0.1
    if moisture > 80.0:
        return 0.2
    if 10.0 <= moisture < 20.0:
        return 0.1 + (moisture - 10.0) * (0.9 / 10.0)
    # 50.0 < moisture <= 80.0
    return 1.0 - (moisture - 50.0) * (0.8 / 30.0)

def normalize_temperature(temp):
    if temp is None:
        return 0.5
    # Optimal: 15°C - 30°C
    # Extreme: <5°C or >45°C -> 0.1
    if 15.0 <= temp <= 30.0:
        return 1.0
    if temp < 5.0 or temp > 45.0:
        return 0.1
    if 5.0 <= temp < 15.0:
        return 0.1 + (temp - 5.0) * (0.9 / 10.0)
    # 30.0 < temp <= 45.0
    return 1.0 - (temp - 30.0) * (0.9 / 15.0)

def normalize_ec(ec):
    if ec is None:
        return 0.5
    # Optimal: <= 1.0 mS/cm
    # High salinity: >= 4.0 mS/cm -> 0.0
    if ec <= 1.0:
        return 1.0
    if ec >= 4.0:
        return 0.0
    return (4.0 - ec) / 3.0

def calculate_mshi(reading):
    s_ph = normalize_ph(reading.get("ph"))
    s_n = normalize_nitrogen(reading.get("nitrogen"))
    s_p = normalize_phosphorus(reading.get("phosphorus"))
    s_k = normalize_potassium(reading.get("potassium"))
    s_moisture = normalize_moisture(reading.get("moisture"))
    s_temp = normalize_temperature(reading.get("temperature"))
    s_ec = normalize_ec(reading.get("ec"))

    weights = {
        "ph": 0.20,
        "n": 0.15,
        "p": 0.15,
        "k": 0.15,
        "moisture": 0.15,
        "temp": 0.10,
        "ec": 0.10
    }

    weighted_score = (
        weights["ph"] * s_ph +
        weights["n"] * s_n +
        weights["p"] * s_p +
        weights["k"] * s_k +
        weights["moisture"] * s_moisture +
        weights["temp"] * s_temp +
        weights["ec"] * s_ec
    )

    return round(weighted_score * 100.0, 1)
