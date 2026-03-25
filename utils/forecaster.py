import pandas as pd
import numpy as np

def weighted_hourly_forecast(df: pd.DataFrame) -> pd.DataFrame:
    """
    Exponentially weighted hour-of-day forecast.
    Recent events count more than old ones (14-day decay).
    Returns 24-row DataFrame with columns: hour, predicted_intrusions, confidence
    """
    if df.empty or len(df) < 10:
        return pd.DataFrame({
            "hour": range(24), 
            "predicted_intrusions": [0.0]*24,
            "confidence": ["Low"]*24
        })
    
    df = df.copy()
    df["dt"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["dt"])
    df["hour"] = df["dt"].dt.hour
    
    now = pd.Timestamp.now()
    df["days_ago"] = (now - df["dt"]).dt.total_seconds() / 86400
    df["weight"] = np.exp(-df["days_ago"] / 14.0)  # 14-day half-life
    
    results = []
    for h in range(24):
        mask = df["hour"] == h
        count = mask.sum()
        if count == 0:
            results.append({"hour": h, "predicted_intrusions": 0.0, "confidence": "Low"})
            continue
        
        # Weighted event rate
        w_rate = df.loc[mask, "weight"].sum() / df["weight"].sum()
        predicted = round(w_rate * len(df) * 0.15, 2)
        
        confidence = "High" if count >= 5 else "Medium" if count >= 2 else "Low"
        results.append({"hour": h, "predicted_intrusions": predicted, "confidence": confidence})
    
    return pd.DataFrame(results)

def get_risk_score(df: pd.DataFrame, field_id: str = None) -> dict:
    """Compute overall risk score 0-100 for tonight based on history."""
    if df.empty:
        return {"score": 0, "label": "Unknown", "reason": "No data"}
    
    tonight_hours = list(range(18, 24)) + list(range(0, 6))
    df["dt"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["hour"] = df["dt"].dt.hour
    
    if field_id:
        df = df[df["field_id"] == field_id]
    
    night_events = df[df["hour"].isin(tonight_hours)]
    total = max(len(df), 1)
    
    high_risk = len(df[df["threat_level"] == "High"]) if "threat_level" in df.columns else 0
    night_ratio = len(night_events) / total
    
    score = int(min(100, (high_risk * 15) + (night_ratio * 60) + (total * 0.5)))
    
    label = "Critical" if score >= 75 else "High" if score >= 50 else "Medium" if score >= 25 else "Low"
    return {"score": score, "label": label, "night_events": len(night_events), "high_risk": high_risk}
