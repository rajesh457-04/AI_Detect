import streamlit as st
import pandas as pd
import os
from utils.data_store import COLUMNS, FIELD_COLUMNS, CAMERA_COLUMNS, DATA_FILE, FIELDS_FILE, CAMERAS_FILE

# --- 1. Data Loader Functions ---

@st.cache_data(ttl=60) # Cache for 60 seconds to avoid stale data while allowing performance
def load_detection_logs():
    if not os.path.exists(DATA_FILE):
        return pd.DataFrame(columns=COLUMNS)
    try:
        return pd.read_csv(DATA_FILE)
    except Exception:
        return pd.DataFrame(columns=COLUMNS)

@st.cache_data(ttl=60)
def load_fields():
    if not os.path.exists(FIELDS_FILE):
        return pd.DataFrame(columns=FIELD_COLUMNS)
    try:
        return pd.read_csv(FIELDS_FILE)
    except Exception:
        return pd.DataFrame(columns=FIELD_COLUMNS)

@st.cache_data(ttl=60)
def load_cameras():
    if not os.path.exists(CAMERAS_FILE):
        return pd.DataFrame(columns=CAMERA_COLUMNS)
    try:
        return pd.read_csv(CAMERAS_FILE)
    except Exception:
        return pd.DataFrame(columns=CAMERA_COLUMNS)

# --- 2. Event Filtering Functions ---

def filter_by_animal(df, animal_name):
    if df.empty or animal_name == "All" or animal_name is None:
        return df
    return df[df["animal_name"] == animal_name]

def filter_by_camera(df, camera_id):
    if df.empty or camera_id == "All" or camera_id is None:
        return df
    return df[df["camera_id"] == str(camera_id)]

def filter_by_field(df, field_id):
    if df.empty or field_id == "All" or field_id is None:
        return df
    return df[df["field_id"] == str(field_id)]

def filter_by_date(df, start_date, end_date):
    if df.empty or start_date is None or end_date is None:
        return df
    if "timestamp" not in df.columns:
        return df
    df_copy = df.copy()
    df_copy["date"] = pd.to_datetime(df_copy["timestamp"], errors="coerce").dt.date
    return df_copy[(df_copy["date"] >= start_date) & (df_copy["date"] <= end_date)].drop(columns=["date"])

# --- 3. Shared Analytics Functions ---

def get_total_detections():
    df = load_detection_logs()
    return len(df)

def get_high_risk_events():
    df = load_detection_logs()
    if df.empty or "threat_level" not in df.columns:
        return 0
    return len(df[df["threat_level"] == "High"])

def get_species_counts():
    df = load_detection_logs()
    if df.empty or "animal_name" not in df.columns:
        return pd.DataFrame(columns=["Species", "Count"])
    counts = df["animal_name"].value_counts().reset_index()
    counts.columns = ["Species", "Count"]
    return counts

def get_intrusion_timeline():
    df = load_detection_logs()
    if df.empty or "timestamp" not in df.columns:
        return pd.DataFrame(columns=["Time", "Detections"])
    
    df_copy = df.copy()
    df_copy["Time"] = pd.to_datetime(df_copy["timestamp"], errors="coerce").dt.floor("H")
    time_counts = df_copy.groupby("Time").size().reset_index(name="Detections")
    return time_counts

def get_field_intrusion_stats():
    df = load_detection_logs()
    if df.empty or "field_id" not in df.columns:
        return pd.DataFrame(columns=["Field", "Total Intrusions", "High Risk Events"])
    
    stats = []
    for field_id, group in df.groupby("field_id"):
        hi_risk = len(group[group["threat_level"] == "High"]) if "threat_level" in group.columns else 0
        stats.append({
            "Field ID": field_id,
            "Total Intrusions": len(group),
            "High Risk Events": hi_risk
        })
    return pd.DataFrame(stats)

def get_camera_intrusion_stats():
    df = load_detection_logs()
    if df.empty or "camera_id" not in df.columns:
        return pd.DataFrame(columns=["Camera ID", "Total Intrusions", "High Risk Events"])
    
    stats = []
    for camera_id, group in df.groupby("camera_id"):
        hi_risk = len(group[group["threat_level"] == "High"]) if "threat_level" in group.columns else 0
        stats.append({
            "Camera ID": camera_id,
            "Total Intrusions": len(group),
            "High Risk Events": hi_risk
        })
    return pd.DataFrame(stats)
