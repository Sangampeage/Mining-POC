def get_decision_recommendation(reading, mshi, msdi, contamination_band):
    """
    reading: dict of raw reading values (ph, nitrogen, phosphorus, potassium, moisture, temperature, ec)
    mshi: float MSHI score
    msdi: float MSDI score
    contamination_band: str risk level (Low, Moderate, High, Critical)
    """
    actions = []
    
    # Check for critical contamination
    if contamination_band in ["High", "Critical"]:
        actions.append(f"Elevated contamination risk detected ({contamination_band} risk). Recommended action: Establish runoff containment barriers and schedule laboratory core soil testing.")
        
    # Check for rapid degradation
    if msdi >= 60.0:
        actions.append(f"Soil health is degrading rapidly (MSDI = {msdi}). Recommended action: Restrict heavy machinery movement in this zone and apply organic compost mulch to check degradation.")
        
    # Parameter-specific checks for poor health (MSHI < 60)
    if mshi < 60.0:
        ph = reading.get("ph")
        n = reading.get("nitrogen")
        p = reading.get("phosphorus")
        k = reading.get("potassium")
        moisture = reading.get("moisture")
        ec = reading.get("ec")
        
        if ph is not None:
            if ph < 5.5:
                actions.append(f"Severe soil acidification (pH {ph} < 5.5). Recommended action: Apply agricultural lime (calcium carbonate) at 2-3 tonnes/acre.")
            elif ph > 8.0:
                actions.append(f"Soil alkalinity is high (pH {ph} > 8.0). Recommended action: Incorporate elemental sulfur or organic peat moss.")
                
        if n is not None and n < 40.0:
            actions.append(f"Nitrogen depletion detected (N = {n} mg/kg). Recommended action: Apply composted manure or plant nitrogen-fixing legumes (e.g. clover).")
            
        if p is not None and p < 15.0:
            actions.append(f"Phosphorus depletion detected (P = {p} mg/kg). Recommended action: Mix in bone meal or rock phosphate fertilizer.")
            
        if k is not None and k < 50.0:
            actions.append(f"Potassium depletion detected (K = {k} mg/kg). Recommended action: Apply potassium sulfate or wood ash to soil.")
            
        if moisture is not None:
            if moisture < 12.0:
                actions.append(f"Critical soil dryness (Moisture = {moisture}%). Recommended action: Trigger irrigation systems and deploy straw mulch to conserve moisture.")
            elif moisture > 75.0:
                actions.append(f"Waterlogging detected (Moisture = {moisture}%). Recommended action: Clear blockages in field drainage channels.")
                
        if ec is not None and ec > 2.5:
            actions.append(f"Salinity build-up detected (EC = {ec} mS/cm). Recommended action: Flush the root zone with fresh water and verify soil drainage performance.")

    # Default if no issues triggered
    if not actions:
        if mshi >= 80.0:
            actions.append("Soil health is optimal. Recommended action: Continue routine monitoring.")
        else:
            actions.append("Soil is in satisfactory condition. Recommended action: Routine monitoring and standard seasonal fertilization.")
            
    # Combine actions into a bulleted list or a paragraph
    return " · ".join(actions)
