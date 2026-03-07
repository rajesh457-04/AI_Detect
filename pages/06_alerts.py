import streamlit as st
import pandas as pd
import datetime
from utils.system_data import load_detection_logs

st.set_page_config(page_title="Wildlife Alerts", page_icon="🚨", layout="wide")

def get_severity(row):
    animal = row.get("animal_name", "Unknown")
    threat = row.get("threat_level", "Low")
    duration = row.get("duration_sec", 0)
    
    # Check for NaN durations
    if pd.isna(duration):
        duration = 0
        
    if (animal == "Elephant" and duration > 5) or (threat == "High" and duration > 10):
        return "Critical"
    elif threat == "High" or (threat == "Medium" and duration > 10):
        return "High"
    elif threat == "Medium":
        return "Medium"
    else:
        return "Low"

def show_alerts():
    # 1. Page Header
    st.title("🚨 Wildlife Alert & Incident Management")
    st.subheader("Real-time threat monitoring for agricultural protection")
    st.markdown("---")

    df = load_detection_logs()

    if df.empty:
        st.info("No alerts detected yet. System is clear.")
        return

    # Data prep
    if 'timestamp' in df.columns:
        df['timestamp_dt'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df['hour'] = df['timestamp_dt'].dt.hour
        df['date'] = df['timestamp_dt'].dt.date
    
    has_duration = 'duration_sec' in df.columns

    # 8. Alert Severity Indicator (Map to df)
    df['Severity'] = df.apply(get_severity, axis=1)

    # 2. Alert Summary Panel
    st.subheader("Current Monitoring Metrics")
    total_alerts = len(df)
    high_risk_alerts = len(df[df['threat_level'] == 'High']) if 'threat_level' in df.columns else 0
    active_incidents = len(df[df['alert_status'] == 'Unresolved']) if 'alert_status' in df.columns else 0
    
    long_durations = 0
    if has_duration:
        long_durations = len(df[df['duration_sec'] > 10.0])

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Alerts", total_alerts)
    with col2:
        st.metric("High Risk Alerts", high_risk_alerts, delta="Critical", delta_color="inverse")
    with col3:
        st.metric("Active Incidents", active_incidents)
    with col4:
        st.metric("Long Duration Intrusions", long_durations)

    st.markdown("---")

    # Layout for advanced alerts
    alert_col1, alert_col2 = st.columns(2)

    with alert_col1:
        # 3. Critical Intrusion Alerts
        st.subheader("Critical Intrusion Alerts")
        if 'threat_level' in df.columns:
            critical_df = df[df['threat_level'] == 'High'].sort_values('timestamp_dt', ascending=False)
            if not critical_df.empty:
                for _, row in critical_df.head(5).iterrows():
                    animal = row.get('animal_name', 'Unknown')
                    field = row.get('field_name', row.get('camera_id', 'Unknown'))
                    trk_id = row.get('tracking_id', 'N/A')
                    conf = row.get('confidence', 0.0)
                    dur = row.get('duration_sec', 'N/A')
                    ts = row.get('timestamp', 'N/A')
                    sev = row.get('Severity', 'High')
                    
                    msg = f"**{animal}** | Field: {field} | Track ID: {trk_id} | Conf: {conf:.2f} | Dur: {dur}s | {ts} | **Sev: {sev}**"
                    st.error(msg)
            else:
                st.success("No critical intrusions at the moment.")

        # 4. Long Duration Intrusion Alerts
        st.subheader("Long Duration Alerts (>10s)")
        if has_duration:
            long_dur_df = df[df['duration_sec'] > 10.0].sort_values('timestamp_dt', ascending=False)
            if not long_dur_df.empty:
                st.warning("⚠️ Animals remaining inside field for extended durations.")
                for _, row in long_dur_df.head(5).iterrows():
                    animal = row.get('animal_name', 'Unknown')
                    dur = row.get('duration_sec', 0.0)
                    ts = row.get('timestamp', 'N/A')
                    st.warning(f"{animal} lingered for {dur:.1f} seconds at {ts}.")
            else:
                st.info("No long duration intrusions.")

    with alert_col2:
        # 5. Repeated Intrusion Detection
        st.subheader("Repeated Intrusions")
        if 'hour' in df.columns and 'date' in df.columns and 'animal_name' in df.columns:
            # Group by animal, date, and hour
            grouped = df.groupby(['animal_name', 'date', 'hour']).size().reset_index(name='count')
            repeated = grouped[grouped['count'] > 3]
            
            if not repeated.empty:
                for _, row in repeated.iterrows():
                    an = row['animal_name']
                    d = row['date']
                    h = row['hour']
                    cnt = row['count']
                    st.error(f"🔄 **{an}** entered field {cnt} times between {h}:00-{h+1}:00 on {d}.")
            else:
                st.success("No repeated clustering detected recently.")

        # 6. Anomaly Detection
        st.subheader("AI Anomaly Detection")
        if 'hour' in df.columns:
            hour_counts = df.groupby('hour').size()
            avg_per_hour = hour_counts.mean()
            
            current_hour = datetime.datetime.now().hour
            current_count = hour_counts.get(current_hour, 0)
            
            # Simple baseline check
            if avg_per_hour > 0 and current_count > (2 * avg_per_hour):
                st.error(f"🚨 Anomalous Event: Unusual wildlife activity detected tonight! ({current_count} detections this hour vs avg {avg_per_hour:.1f})")
            else:
                st.info(f"Activity levels are currently normal. ({current_count} detections this hour vs avg {avg_per_hour:.1f})")

    st.markdown("---")

    # 7. Incident Log Table
    st.subheader("Incident Log")
    st.caption("Complete event history with dynamic severity markings.")
    
    display_cols = []
    if 'animal_name' in df.columns: display_cols.append('animal_name')
    if 'threat_level' in df.columns: display_cols.append('threat_level')
    if 'Severity' in df.columns: display_cols.append('Severity')
    if 'tracking_id' in df.columns: display_cols.append('tracking_id')
    if has_duration: display_cols.append('duration_sec')
    if 'timestamp' in df.columns: display_cols.append('timestamp')
    if 'field_name' in df.columns: display_cols.append('field_name')
    elif 'camera_id' in df.columns: display_cols.append('camera_id')
    
    final_cols = [c for c in display_cols if c in df.columns]
    
    st.dataframe(
        df[final_cols].sort_values(by="timestamp", ascending=False), 
        use_container_width=True, 
        hide_index=True
    )

if __name__ == "__main__":
    show_alerts()
