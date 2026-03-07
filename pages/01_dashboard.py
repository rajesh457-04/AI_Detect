import streamlit as st
import pandas as pd
import os
import time

from utils.system_data import load_detection_logs, load_fields, get_species_counts
from utils.threat_mapping import get_threat_level

st.set_page_config(page_title="AgroShield Dashboard", page_icon="🛡️", layout="wide")

def calculate_risk_score(df):
    if df.empty or "threat_level" not in df.columns:
        return 0, "Low"
    
    # High Risk = 3, Medium = 2, Low = 1
    score = 0
    for threat in df["threat_level"]:
        if threat == "High":
            score += 3
        elif threat == "Medium":
            score += 2
        elif threat == "Low":
            score += 1

    # Normalize roughly to 0-100 (cap at 100)
    # This is an arbitrary normalization just for UI purposes based on recent history
    # Let's say 10 high-threats = 100 risk score
    normalized_score = min(int((score / 30) * 100), 100)
    
    if normalized_score >= 70:
        level = "High"
    elif normalized_score >= 30:
        level = "Medium"
    else:
        level = "Low"
        
    return normalized_score, level

def show_dashboard():
    # 1. Header
    st.title("AgroShield – AI Wildlife Detection & Management Platform")
    st.subheader("AI-powered agricultural protection system")
    st.markdown("---")

    # Fetch Data
    df = load_detection_logs()
    fields_df = load_fields()
    
    # 2. System Health Panel
    st.subheader("System Health")
    model_loaded = os.path.exists("models/best.pt")
    model_status = "Loaded ✅" if model_loaded else "Not Loaded ❌"
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="Model Status", value=model_status)
    with col2:
        st.metric(label="Detection Engine", value="Active 🟢")
    with col3:
        st.metric(label="Fields Monitored", value=str(len(fields_df)))
    with col4:
        st.metric(label="Total Detections", value=str(len(df)))

    st.markdown("---")

    # 3. Farm Risk Score Panel & 4. Recent Alerts Panel
    col_risk, col_alerts = st.columns([1, 1.5])

    with col_risk:
        st.subheader("Farm Risk Score")
        with st.container(border=True):
            score, level = calculate_risk_score(df)
            
            # Color coding the indicator
            if level == "High":
                st.error(f"## {score} / 100\n🔥 **Risk Level:** {level}")
            elif level == "Medium":
                st.warning(f"## {score} / 100\n⚠️ **Risk Level:** {level}")
            else:
                st.success(f"## {score} / 100\n✅ **Risk Level:** {level}")

    with col_alerts:
        st.subheader("Recent High-Risk Alerts")
        with st.container(border=True):
            if not df.empty and "threat_level" in df.columns:
                high_risk_df = df[df["threat_level"] == "High"].tail(5)
                
                if high_risk_df.empty:
                    st.success("No recent high-risk detections.")
                else:
                    for _, row in high_risk_df.iloc[::-1].iterrows():
                        animal = row.get("animal_name", "Unknown")
                        camera = row.get("camera_id", "Unknown")
                        timestamp = row.get("timestamp", "Unknown")
                        
                        st.error(f"🚨 **{animal}** detected at **{camera}** | 🕒 {timestamp}")
            else:
                st.info("No detections recorded.")

    st.markdown("---")

    # 5. Species Distribution Chart & 6. Intrusion Trend Chart
    st.subheader("Wildlife Analytics")
    col_dist, col_trend = st.columns(2)

    with col_dist:
        st.markdown("**Species Distribution**")
        animal_df = get_species_counts()
        if not animal_df.empty:
            st.bar_chart(animal_df.set_index("Species"))
        else:
            st.info("No species data available.")

    with col_trend:
        st.markdown("**Intrusion Trend (Detections over time)**")
        if not df.empty and "timestamp" in df.columns:
            try:
                # Group by day
                df["timestamp_dt"] = pd.to_datetime(df["timestamp"])
                df["Date"] = df["timestamp_dt"].dt.date
                trend_data = df["Date"].value_counts().sort_index()
                st.line_chart(trend_data)
            except Exception:
                st.warning("Could not parse timestamps for trend chart.")
        else:
            st.info("No trend data available.")

    st.markdown("---")

    # 7. AI Insights Section
    with st.expander("🤖 AI Insights", expanded=False):
        if not df.empty:
            most_active = df["animal_name"].mode()[0] if not df["animal_name"].mode().empty else "None"
            high_threats_total = len(df[df["threat_level"] == "High"]) if "threat_level" in df.columns else 0
            
            # Calculate peak hour
            if "timestamp_dt" in df.columns:
                peak_hour = df["timestamp_dt"].dt.hour.mode()[0] if not df["timestamp_dt"].mode().empty else "N/A"
                if peak_hour != "N/A":
                    peak_hour_str = f"{peak_hour}:00 - {peak_hour+1}:00"
            else:
                peak_hour_str = "N/A"

            st.write(f"- **Most active animal:** {most_active}")
            st.write(f"- **Peak intrusion hour:** {peak_hour_str}")
            st.write(f"- **Total high-risk events:** {high_threats_total}")
        else:
            st.write("Insufficient data to generate AI insights.")

    st.markdown("---")

    # 8. Prediction Preview Panel
    st.subheader("AI Intrusion Forecast")
    with st.container(border=True):
        st.info("🔮 Prediction module will analyze historical wildlife activity to forecast future intrusions. (Connects to `08_intrusion_prediction.py`)")

if __name__ == "__main__":
    show_dashboard()
