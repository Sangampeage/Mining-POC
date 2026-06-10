from scipy.stats import linregress
import numpy as np

def calculate_msdi(mshi_history):
    """
    mshi_history: list of float MSHI scores, from oldest to newest.
    Expected length: up to 30.
    """
    if len(mshi_history) < 2:
        return 10.0  # Default to "Stable" (0-20 range) if insufficient history

    # Generate x indices (e.g. 0, 1, 2, ..., N-1)
    x = np.arange(len(mshi_history))
    y = np.array(mshi_history)
    
    slope, intercept, r_value, p_value, std_err = linregress(x, y)
    
    # If slope is positive or zero (improving or stable health)
    if slope >= 0:
        # Map positive slopes to a small stable MSDI (0 to 15)
        # Higher positive slope -> lower MSDI (more stable)
        return max(0.0, round(10.0 - slope * 10, 1))
    
    # If slope is negative (degradation)
    # A slope of -0.5 (dropping 15 points in 30 readings) represents Critical (MSDI ~ 100)
    # We map MSDI = 10.0 + (-slope * 180)
    msdi = 10.0 + (-slope * 180.0)
    return min(100.0, round(msdi, 1))
