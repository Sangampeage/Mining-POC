def determine_contamination_risk(ec, lab_result):
    """
    ec: float, Electrical Conductivity from sensor reading
    lab_result: dict, latest lab result for the node containing:
                - heavy_metal_mg_kg (float)
                - soc_percent (float)
                - risk_override (str)
    """
    risk_levels = ["Low", "Moderate", "High", "Critical"]
    
    # Assess based on sensor EC
    ec_risk = "Low"
    if ec is not None:
        if ec >= 3.0:
            ec_risk = "Critical"
        elif ec >= 2.0:
            ec_risk = "High"
        elif ec >= 1.5:
            ec_risk = "Moderate"
            
    # Assess based on lab heavy metal levels
    lab_risk = "Low"
    if lab_result and "heavy_metal_mg_kg" in lab_result:
        heavy_metal = lab_result["heavy_metal_mg_kg"]
        if heavy_metal >= 200.0:
            lab_risk = "Critical"
        elif heavy_metal >= 100.0:
            lab_risk = "High"
        elif heavy_metal >= 50.0:
            lab_risk = "Moderate"

    # Resolve risk: pick the higher of EC and Lab
    resolved_index = max(risk_levels.index(ec_risk), risk_levels.index(lab_risk))
    resolved_risk = risk_levels[resolved_index]
    
    # Apply lab risk override if it exists and is higher
    if lab_result and "risk_override" in lab_result:
        override = lab_result["risk_override"].strip().capitalize()
        # Handle 'Mod' abbreviation from database
        if override == "Mod":
            override = "Moderate"
        if override in risk_levels:
            override_index = risk_levels.index(override)
            if override_index > resolved_index:
                resolved_risk = override
                
    return resolved_risk
