import streamlit as st
import pandas as pd
import plotly.express as px
from utils.system_data import load_detection_logs

st.set_page_config(page_title="Intrusion Prediction", page_icon="🔮", layout="wide")

def show_prediction():
    # --- Section 1: Page Header ---
    st.title("🔮 Wildlife Intrusion Prediction")
    st.subheader("AI-powered forecasting of wildlife activity")
    st.markdown("---")

    # --- Section 2: Data Preparation ---
    df = load_detection_logs()
    
    if df.empty or 'timestamp' not in df.columns:
        st.warning("Not enough data to generate predictions.")
        return

    # Convert timestamp and extract features
    df['datetime'] = pd.to_datetime(df['timestamp'], errors='coerce')
    df = df.dropna(subset=['datetime'])
    
    if df.empty:
        st.warning("Not enough valid data to generate predictions.")
        return

    df['hour'] = df['datetime'].dt.hour
    df['day_of_week'] = df['datetime'].dt.day_name()

    # --- Section 4, 5, 6: Computation Logic ---
    # Find peak intrusion hour
    hour_counts = df['hour'].value_counts()
    peak_hour = hour_counts.idxmax() if not hour_counts.empty else 0
    peak_hour_str = f"{peak_hour:02d}:00 - {(peak_hour+1):02d}:00"

    # Find most likely species
    species_counts = df['animal_name'].value_counts()
    top_species = species_counts.idxmax() if not species_counts.empty else "Unknown"

    # Find highest risk field (Field with the most 'High' threat level detections)
    high_risk_field = "Unknown"
    if 'threat_level' in df.columns and 'field_id' in df.columns:
        high_risk_df = df[df['threat_level'] == 'High']
        if not high_risk_df.empty:
            field_counts = high_risk_df['field_id'].value_counts()
            if not field_counts.empty:
                high_risk_field = field_counts.idxmax()
        elif not df.empty:
            # Fallback to field with most detections period if no High risk exists yet
            high_risk_field = df['field_id'].value_counts().idxmax()

    # --- Section 9: Prediction Summary Panel ---
    st.subheader("Prediction Overview")
    c1, c2, c3 = st.columns(3)
    
    with c1:
        st.metric("Predicted Peak Intrusion Time", peak_hour_str, delta="High Activity Expected", delta_color="inverse")
    with c2:
        st.metric("Most Likely Animal Intruder", top_species)
    with c3:
        st.metric("Highest Risk Field", high_risk_field, delta="Requires Attention", delta_color="inverse")

    st.markdown("---")
    
    # Text Outputs for Sections 4, 5, 6
    st.success(f"**Predicted peak intrusion time:** {peak_hour_str}")
    st.info(f"**Most likely animal intruder:** {top_species}")
    st.error(f"**Field {high_risk_field}** has the highest wildlife intrusion risk tonight.")
    
    st.markdown("---")

    # --- Section 3: Intrusion Time Analysis ---
    st.subheader("Intrusions by Hour of Day")
    
    # Fill in all 24 hours so the chart looks complete even if some hours have 0 detections
    hour_dist = hour_counts.reindex(range(24), fill_value=0).reset_index()
    hour_dist.columns = ['Hour of Day', 'Number of Detections']
    
    fig_bar = px.bar(
        hour_dist, 
        x="Hour of Day", 
        y="Number of Detections", 
        title="Historical Detections by Hour",
        labels={'Hour of Day': 'Hour (0-23)', 'Number of Detections': 'Total Incidents'},
        color="Number of Detections",
        color_continuous_scale="Reds"
    )
    fig_bar.update_xaxes(tickmode='linear', tick0=0, dtick=1)
    st.plotly_chart(fig_bar, use_container_width=True)

    # --- Section 7: Intrusion Probability Chart ---
    st.subheader("Intrusion Probability Forecast")
    
    # Calculate simple probability distribution based on historical hour frequency
    total_events = len(df)
    hour_dist['Probability (%)'] = (hour_dist['Number of Detections'] / total_events) * 100
    
    fig_prob = px.line(
        hour_dist,
        x="Hour of Day",
        y="Probability (%)",
        title="Predicted Intrusion Probability across 24 Hours",
        markers=True,
        line_shape="spline"
    )
    fig_prob.update_traces(line_color="#ff4b4b", marker=dict(size=8, color="white", line=dict(width=2, color="#ff4b4b")))
    fig_prob.update_xaxes(tickmode='linear', tick0=0, dtick=1)
    fig_prob.update_yaxes(range=[0, max(hour_dist['Probability (%)']) + 10])
    st.plotly_chart(fig_prob, use_container_width=True)

    st.markdown("---")

    # --- Section 8: Future AI Model Placeholder ---
    st.subheader("Automated AI Forecasting")
    with st.expander("🤖 Advanced AI Prediction Model architecture"):
        st.write("""
        Currently, AgroShield utilizes historical statistical distribution to map prediction probabilities. 
        As the system scales and accumulates massive datasets spanning multiple temporal seasons, the 
        prediction engine can be seamlessly upgraded to incorporate:
        
        * **Time-Series Forecasting Frameworks (e.g., Prophet, ARIMA)**
        * **Machine Learning Regression Models**
        * **Deep Learning via Long Short-Term Memory (LSTM) Networks**
        
        This will allow the platform to identify highly non-linear intrusion patterns based on complex covariates 
        like weather patterns, lunar cycles, and seasonal crop cycles directly from edge-node telemetry.
        """)
        
if __name__ == "__main__":
    show_prediction()
