import streamlit as st
import pandas as pd
import plotly.express as px
from utils.system_data import load_detection_logs, load_cameras
st.set_page_config(page_title="Analytics", page_icon="📈", layout="wide")

def show_analytics():
    # 2. Page Title
    st.title("📈 Wildlife Detection Analytics")
    st.write("Data-driven insights into wildlife activity and system performance.")
    st.markdown("---")

    # 3. Data Access
    df = load_detection_logs()

    if df.empty:
        st.info("No data available for analysis yet.")
        return

    # Pre-processing
    if "timestamp" in df.columns:
        df["timestamp_dt"] = pd.to_datetime(df["timestamp"], errors='coerce')
    
    # 4a. Analytics Summary Section
    total_detections = len(df)
    
    high_threat_count = 0
    if "threat_level" in df.columns:
        high_threat_count = len(df[df["threat_level"] == "High"])
        
    most_freq_animal = "None"
    if "animal_name" in df.columns and not df.empty:
        mode_res = df["animal_name"].mode()
        if not mode_res.empty:
            most_freq_animal = mode_res[0]

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Detections", total_detections)
    with col2:
        st.metric("High-Threat Events", high_threat_count, delta_color="inverse")
    with col3:
        st.metric("Most Frequent Species", most_freq_animal)

    st.markdown("---")

    # 4b & 4c. Distribution Analysis
    st.subheader("Distribution Analysis")
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("#### Detections by Species")
        if "animal_name" in df.columns:
            animal_counts = df["animal_name"].value_counts()
            st.bar_chart(animal_counts)
        else:
            st.warning("Animal name data missing.")

    with c2:
        st.markdown("#### Threat Level Distribution")
        if "threat_level" in df.columns:
            threat_counts = df["threat_level"].value_counts()
            st.bar_chart(threat_counts, color="#FF4B4B")
        else:
            st.warning("Threat level data missing.")

    st.markdown("---")

    # 4d. Time-based Analysis
    st.subheader("Temporal Trends")
    if "timestamp_dt" in df.columns:
        # Group by Date
        time_df = df.copy()
        time_df["Date"] = time_df["timestamp_dt"].dt.date
        date_counts = time_df["Date"].value_counts().sort_index()
        
        st.line_chart(date_counts)
        st.caption("Detections per Day")
    else:
        st.info("Timestamp data insufficient for trend analysis.")

    st.markdown("---")

    # 4e. Location-based Analysis
    st.subheader("Location / Field Activity")
    
    # Heatmap Generation
    c_df = load_cameras()
    
    if not df.empty and 'camera_id' in df.columns and not c_df.empty:
        # Group detections by camera_id
        cam_detects = df.groupby('camera_id').size().reset_index(name='Detection Count')
        
        # Ensure camera strings match for merging
        cam_detects['camera_id'] = cam_detects['camera_id'].astype(str)
        c_df['camera_id'] = c_df['camera_id'].astype(str)
        
        # Merge with camera coordinates
        heat_df = pd.merge(cam_detects, c_df[['camera_id', 'latitude', 'longitude', 'field_id']], on='camera_id', how='inner')
        
        if not heat_df.empty:
            st.markdown("### Wildlife Intrusion Heatmap")
            st.caption("Identify wildlife entry hotspots across monitored farm areas")
            
            # Draw Density Mapbar
            fig_map = px.density_mapbox(
                heat_df, 
                lat='latitude', 
                lon='longitude', 
                z='Detection Count', 
                radius=40,
                center=dict(lat=heat_df['latitude'].mean(), lon=heat_df['longitude'].mean()), 
                zoom=14,
                mapbox_style="carto-positron",
                color_continuous_scale="Viridis",
                hover_data=["camera_id", "field_id"]
            )
            st.plotly_chart(fig_map, use_container_width=True)
            
            # Intrusion Ranking Table
            st.markdown("#### Top 5 Most Active Zones")
            st.dataframe(
                heat_df.sort_values("Detection Count", ascending=False).head(5).drop(columns=['latitude', 'longitude']), 
                use_container_width=True, 
                hide_index=True
            )
            
            # Automated Heat Insights
            top_cam = heat_df.sort_values("Detection Count", ascending=False).iloc[0]
            st.info(f"💡 **Insight:** Camera **{top_cam['camera_id']}** (Assigned to Field **{top_cam['field_id']}**) currently has the highest wildlife activity ({top_cam['Detection Count']} incidents).")
        else:
            st.warning("Could not map cameras to geographic coordinates. Ensure Camera registry contains matching location logic.")
    else:
        st.info("Insufficient camera or detection data to draw spatial maps.")

if __name__ == "__main__":
    show_analytics()
