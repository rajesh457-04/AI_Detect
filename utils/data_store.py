import pandas as pd
import os
from datetime import datetime

# File paths
DATA_FILE = "detection_log.csv"
FIELDS_FILE = "fields.csv"
CAMERAS_FILE = "cameras.csv"

# Extended detection columns
COLUMNS = [
    "timestamp", "animal_name", "confidence", "threat_level", 
    "source", "camera_id", "alert_status", "tracking_id", 
    "entry_time", "duration_sec", "field_name", "direction",
    "field_id"
]

# Extended fields columns
FIELD_COLUMNS = [
    "field_id", "field_name", "crop_type", "area_size", 
    "latitude", "longitude", "status"
]

# New cameras columns
CAMERA_COLUMNS = [
    "camera_id", "camera_name", "field_id", "latitude", "longitude", "status"
]

def initialize_data_store():
    if not os.path.exists(DATA_FILE):
        df = pd.DataFrame(columns=COLUMNS)
        df.to_csv(DATA_FILE, index=False)

def initialize_field_store():
    if not os.path.exists(FIELDS_FILE):
        df = pd.DataFrame(columns=FIELD_COLUMNS)
        df.to_csv(FIELDS_FILE, index=False)

def initialize_camera_store():
    if not os.path.exists(CAMERAS_FILE):
        df = pd.DataFrame(columns=CAMERA_COLUMNS)
        df.to_csv(CAMERAS_FILE, index=False)

def clear_detection_history():
    if os.path.exists(DATA_FILE):
        os.remove(DATA_FILE)
    initialize_data_store()
    return True

# Modified for standard detections if needed, though live monitoring uses custom append
def add_detection(animal_name, confidence, threat_level, source, camera_id="CAM-01", alert_status="Unresolved", check_cooldown=False, cooldown=0, tracking_id=None, duration=0.0, field_name="Unknown", field_id="FLD-UNK", direction="Unknown"):
    initialize_data_store()
    current_time = datetime.now()
    
    if check_cooldown and cooldown > 0:
        try:
            if os.path.exists(DATA_FILE):
                df = pd.read_csv(DATA_FILE)
                if not df.empty and "animal_name" in df.columns and "timestamp" in df.columns:
                    same_animal_df = df[df["animal_name"] == animal_name]
                    if not same_animal_df.empty:
                        last_ts_str = same_animal_df.iloc[-1]["timestamp"]
                        try:
                            last_time = pd.to_datetime(last_ts_str)
                        except:
                            last_time = None
                        
                        if last_time is not None:
                            delta = (current_time - last_time).total_seconds()
                            if delta < cooldown:
                                return False
        except Exception as e:
            pass

    new_data = {
        "timestamp": current_time.strftime("%Y-%m-%d %H:%M:%S"), 
        "animal_name": animal_name,
        "confidence": confidence,
        "threat_level": threat_level,
        "source": source,
        "camera_id": camera_id,
        "alert_status": alert_status,
        "tracking_id": tracking_id,
        "entry_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
        "duration_sec": duration,
        "field_name": field_name,
        "direction": direction,
        "field_id": field_id
    }
    
    try:
        new_df = pd.DataFrame([new_data])
        if os.path.exists(DATA_FILE):
             existing_df = pd.read_csv(DATA_FILE)
             updated_df = pd.concat([existing_df, new_df], ignore_index=True)
        else:
             updated_df = new_df
        updated_df.to_csv(DATA_FILE, index=False)
        return True
    except Exception as e:
        return False

def get_all_detections():
    if not os.path.exists(DATA_FILE):
        return pd.DataFrame(columns=COLUMNS)
    try:
        return pd.read_csv(DATA_FILE)
    except Exception:
        return pd.DataFrame(columns=COLUMNS)

def get_latest_detection():
    df = get_all_detections()
    if df.empty:
        return None
    return df.iloc[-1].to_dict()

def get_counts_by_animal():
    df = get_all_detections()
    if df.empty:
        return {}
    if "animal_name" in df.columns:
        return df["animal_name"].value_counts().to_dict()
    return {}

def resolve_alert(timestamp):
    if not os.path.exists(DATA_FILE):
        return False
    try:
        df = pd.read_csv(DATA_FILE)
        if "timestamp" in df.columns and "alert_status" in df.columns:
            mask = df["timestamp"] == timestamp
            if mask.any():
                df.loc[mask, "alert_status"] = "Resolved"
                df.to_csv(DATA_FILE, index=False)
                return True
        return False
    except Exception:
        return False

# --- IoT FIELD MGMT FUNCTIONS ---
def add_field(field_id, field_name, crop_type, area_size, latitude, longitude, status="Active"):
    initialize_field_store()
    new_data = {
        "field_id": field_id, 
        "field_name": field_name, 
        "crop_type": crop_type,
        "area_size": area_size,
        "latitude": latitude,
        "longitude": longitude,
        "status": status
    }
    try:
        new_df = pd.DataFrame([new_data])
        if os.path.exists(FIELDS_FILE):
            existing = pd.read_csv(FIELDS_FILE)
            updated = pd.concat([existing, new_df], ignore_index=True)
        else:
            updated = new_df
        updated.to_csv(FIELDS_FILE, index=False)
        return True
    except Exception:
        return False

def get_all_fields():
    if not os.path.exists(FIELDS_FILE):
        return pd.DataFrame(columns=FIELD_COLUMNS)
    try:
        return pd.read_csv(FIELDS_FILE)
    except Exception:
        return pd.DataFrame(columns=FIELD_COLUMNS)

# --- IoT CAMERA MGMT FUNCTIONS ---
def add_camera(camera_id, camera_name, field_id, latitude, longitude, status="Online"):
    initialize_camera_store()
    new_data = {
        "camera_id": camera_id,
        "camera_name": camera_name,
        "field_id": field_id,
        "latitude": latitude,
        "longitude": longitude,
        "status": status
    }
    try:
        new_df = pd.DataFrame([new_data])
        if os.path.exists(CAMERAS_FILE):
            existing = pd.read_csv(CAMERAS_FILE)
            updated = pd.concat([existing, new_df], ignore_index=True)
        else:
            updated = new_df
        updated.to_csv(CAMERAS_FILE, index=False)
        return True
    except Exception:
        return False

def get_all_cameras():
    if not os.path.exists(CAMERAS_FILE):
        return pd.DataFrame(columns=CAMERA_COLUMNS)
    try:
        return pd.read_csv(CAMERAS_FILE)
    except Exception:
        return pd.DataFrame(columns=CAMERA_COLUMNS)

def delete_field(field_id):
    if not os.path.exists(FIELDS_FILE):
        return False
    try:
        df = pd.read_csv(FIELDS_FILE)
        df = df[df["field_id"] != field_id]
        df.to_csv(FIELDS_FILE, index=False)
        return True
    except Exception:
        return False

def update_field(field_id, field_name, crop_type, area_size, latitude, longitude):
    if not os.path.exists(FIELDS_FILE):
        return False
    try:
        df = pd.read_csv(FIELDS_FILE)
        mask = df["field_id"] == field_id
        if mask.any():
            df.loc[mask, "field_name"] = field_name
            df.loc[mask, "crop_type"] = crop_type
            df.loc[mask, "area_size"] = area_size
            df.loc[mask, "latitude"] = latitude
            df.loc[mask, "longitude"] = longitude
            df.to_csv(FIELDS_FILE, index=False)
            return True
        return False
    except Exception:
        return False

def delete_camera(camera_id):
    if not os.path.exists(CAMERAS_FILE):
        return False
    try:
        df = pd.read_csv(CAMERAS_FILE)
        df = df[df["camera_id"] != camera_id]
        df.to_csv(CAMERAS_FILE, index=False)
        return True
    except Exception:
        return False

def update_camera_status(camera_id, status):
    if not os.path.exists(CAMERAS_FILE):
        return False
    try:
        df = pd.read_csv(CAMERAS_FILE)
        mask = df["camera_id"] == camera_id
        if mask.any():
            df.loc[mask, "status"] = status
            df.to_csv(CAMERAS_FILE, index=False)
            return True
        return False
    except Exception:
        return False
