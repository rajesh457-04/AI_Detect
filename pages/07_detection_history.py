import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, date
from utils.system_data import load_detection_logs, filter_by_animal, filter_by_camera, filter_by_field, filter_by_date

st.set_page_config(page_title="Detection History", page_icon="📜", layout="wide")

def show_detection_history():
    # --- Section 1: Page Header ---
    st.title("📜 Wildlife Detection History")
    st.subheader("Search and analyze recorded wildlife events")
    st.markdown("---")

    # --- Section 2: Data Loading ---
    df = load_detection_logs()
    
    if df.empty:
        st.info("No wildlife detections recorded yet.")
        return

    # Convert timestamp column properly
    if 'timestamp' in df.columns:
        df['datetime'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df['date'] = df['datetime'].dt.date
    else:
        st.error("Invalid detection log format.")
        return

    # Ensure required columns exist to prevent crashes
    required_cols = ['animal_name', 'confidence', 'threat_level', 'camera_id', 'field_id', 'tracking_id', 'duration_sec']
    for col in required_cols:
        if col not in df.columns:
            df[col] = "N/A"

    # --- Section 4: Filtering Controls (Sidebar) ---
    st.sidebar.header("🔍 Filter Controls")
    
    min_date = df['date'].min()
    max_date = df['date'].max()
    
    date_filter = st.sidebar.date_input(
        "Date Range",
        value=(min_date, max_date) if pd.notnull(min_date) else None,
        min_value=min_date,
        max_value=max_date
    )

    animal_types = ["All"] + list(df['animal_name'].dropna().unique())
    threat_levels = ["All"] + list(df['threat_level'].dropna().unique())
    camera_ids = ["All"] + list(df['camera_id'].dropna().unique())
    field_ids = ["All"] + list(df['field_id'].dropna().unique())

    sel_animal = st.sidebar.selectbox("Animal Type", options=animal_types)
    sel_threat = st.sidebar.selectbox("Risk Level", options=threat_levels)
    sel_camera = st.sidebar.selectbox("Camera ID", options=camera_ids)
    sel_field = st.sidebar.selectbox("Field ID", options=field_ids)

    # Apply Sidebar Filters
    filtered_df = df.copy()

    if isinstance(date_filter, tuple) and len(date_filter) == 2:
        start_dt, end_dt = date_filter
        filtered_df = filter_by_date(filtered_df, start_dt, end_dt)
        if "date" not in filtered_df.columns:
            filtered_df["date"] = pd.to_datetime(filtered_df["timestamp"]).dt.date
    
    filtered_df = filter_by_animal(filtered_df, sel_animal)
    filtered_df = filter_by_camera(filtered_df, sel_camera)
    filtered_df = filter_by_field(filtered_df, sel_field)
    
    if sel_threat != "All": filtered_df = filtered_df[filtered_df['threat_level'] == sel_threat]

    # --- Section 3: Search System ---
    search_term = st.text_input("Search detections (by Animal, Camera ID, or Field ID)", placeholder="Enter keyword...")
    if search_term:
        search_lower = search_term.lower()
        search_mask = (
            filtered_df['animal_name'].astype(str).str.lower().str.contains(search_lower) |
            filtered_df['camera_id'].astype(str).str.lower().str.contains(search_lower) |
            filtered_df['field_id'].astype(str).str.lower().str.contains(search_lower)
        )
        filtered_df = filtered_df[search_mask]

    st.markdown("---")

    if filtered_df.empty:
        st.warning("No records match your filters.")
        return

    # --- Section 7: Top Intrusions Panel ---
    t1, t2, t3 = st.columns(3)
    
    most_freq_animal = filtered_df['animal_name'].mode()[0] if not filtered_df['animal_name'].empty else "N/A"
    most_act_camera = filtered_df['camera_id'].mode()[0] if not filtered_df['camera_id'].empty else "N/A"
    most_aff_field = filtered_df['field_id'].mode()[0] if not filtered_df['field_id'].empty else "N/A"
    
    with t1:
        st.metric(label="Most Frequent Animal", value=most_freq_animal)
    with t2:
        st.metric(label="Most Active Camera", value=most_act_camera)
    with t3:
        st.metric(label="Most Affected Field", value=most_aff_field)

    st.markdown("---")

    # --- Section 5: Detection Timeline ---
    st.subheader("📈 Detection Timeline")
    
    if 'datetime' in filtered_df.columns:
        # Group by hour for timeline
        timeline_df = filtered_df.copy()
        timeline_df['Time'] = timeline_df['datetime'].dt.floor('H')
        time_counts = timeline_df.groupby('Time').size().reset_index(name='Detections')
        
        fig = px.line(time_counts, x="Time", y="Detections", markers=True, 
                      title="Wildlife Activity Over Time")
        fig.update_layout(xaxis_title="Date/Time", yaxis_title="Number of Detections")
        st.plotly_chart(fig, use_container_width=True)

    # --- Section 6: Event Table ---
    st.subheader("📋 Detection Records")
    
    display_cols = [
        "timestamp", "animal_name", "confidence", "threat_level", 
        "camera_id", "field_id", "tracking_id", "duration_sec"
    ]
    
    # Filter only available columns from display_cols
    actual_cols = [col for col in display_cols if col in filtered_df.columns]
    
    st.dataframe(filtered_df[actual_cols].sort_values(by="timestamp", ascending=False), use_container_width=True, hide_index=True)

    # --- Section 8: Export Data Feature ---
    st.markdown("---")
    csv_data = filtered_df[actual_cols].to_csv(index=False).encode('utf-8')
    st.download_button(
        label="⬇️ Download Detection History",
        data=csv_data,
        file_name=f"agroshield_detections_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv",
    )

    # --- Section 9: Event Investigation Panel ---
    st.subheader("🔎 Event Investigation Panel")
    st.write("Review detailed telemetry for the most recent critically flagged incidents.")
    
    # Show the top 5 most recent events from the filtered dataset for investigation
    recent_events = filtered_df.sort_values(by="timestamp", ascending=False).head(5)
    
    for _, row in recent_events.iterrows():
        t_level = row.get('threat_level', 'N/A')
        emoji = "🔴" if t_level == "High" else "🟡" if t_level == "Medium" else "🟢"
        title = f"{emoji} {row.get('timestamp')} | {row.get('animal_name')} @ {row.get('camera_id')}"
        
        with st.expander(title):
            c1, c2, c3 = st.columns(3)
            with c1:
                st.write(f"**Animal Name:** {row.get('animal_name', 'N/A')}")
                st.write(f"**Confidence:** {row.get('confidence', 'N/A')}")
            with c2:
                st.write(f"**Risk Level:** {t_level}")
                st.write(f"**Duration (sec):** {row.get('duration_sec', 'N/A')}")
            with c3:
                st.write(f"**Camera Base:** {row.get('camera_id', 'N/A')}")
                st.write(f"**Field Assignment:** {row.get('field_id', 'N/A')}")
                
if __name__ == "__main__":
    show_detection_history()
