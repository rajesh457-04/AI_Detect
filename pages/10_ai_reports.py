import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
from utils.system_data import load_detection_logs, load_fields, load_cameras

def generate_gemini_summary(df, report_type="daily"):
    import google.generativeai as genai
    from config import GEMINI_API_KEY
    import json
    
    if not GEMINI_API_KEY:
        return "Add GEMINI_API_KEY to .env (free at aistudio.google.com)"
    
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel("gemini-2.5-flash")
    
    # Build compact stats for context
    stats = {
        "total": len(df),
        "high_risk": len(df[df["threat_level"]=="High"]) if "threat_level" in df.columns else 0,
        "species": df["animal_name"].value_counts().head(5).to_dict() if "animal_name" in df.columns else {},
        "fields": df["field_id"].value_counts().to_dict() if "field_id" in df.columns else {},
        "period": report_type
    }
    
    prompt = f"""You are an agricultural wildlife protection AI.
Write a professional {report_type} farm protection report based on this data:
{json.dumps(stats)}

Include:
1. Executive summary (2 sentences)
2. Key threats identified
3. Top 3 recommended actions for the farmer
4. Risk outlook for next 24 hours

Keep it practical, under 200 words."""
    
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"Report generation failed: {e}"

st.set_page_config(page_title="AI Reports", page_icon="📝", layout="wide")

def show_reports():
    # --- Section 1: Page Header ---
    st.title("📝 Wildlife Monitoring Reports")
    st.subheader("Automated farm protection reports generated from AI detection data")
    st.markdown("---")

    # --- Section 2: Load Detection Data ---
    df = load_detection_logs()
    
    if df.empty or 'timestamp' not in df.columns:
        st.info("No detection data available for report generation.")
        return

    # Prepare datetime
    df['datetime'] = pd.to_datetime(df['timestamp'], errors='coerce')
    df = df.dropna(subset=['datetime'])
    
    if df.empty:
        st.info("No valid detection data available for report generation.")
        return

    df['date'] = df['datetime'].dt.date
    df['hour'] = df['datetime'].dt.hour
    
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    seven_days_ago = today - timedelta(days=7)

    # Use max date in dataset as "today" if real today has no data (for simulation/demo purposes)
    latest_date = df['date'].max()
    is_live = not df[df['date'] == today].empty
    report_date = today if is_live else latest_date
    
    # --- Section 3: Daily Report ---
    st.subheader("📅 Daily Report Summary")
    daily_df = df[df['date'] == report_date]
    
    if daily_df.empty:
        st.write(f"No detections recorded for {report_date}.")
    else:
        d_total = len(daily_df)
        d_high_risk = len(daily_df[daily_df['threat_level'] == 'High']) if 'threat_level' in daily_df.columns else 0
        d_most_freq_animal = daily_df['animal_name'].mode()[0] if not daily_df['animal_name'].empty else "N/A"
        d_most_active_field = daily_df['field_id'].mode()[0] if ('field_id' in daily_df.columns and not daily_df['field_id'].empty) else "N/A"
        
        st.markdown(f"> **Today ({report_date}), {d_total} wildlife intrusions were detected. {d_most_freq_animal} was the most frequent species, with Field {d_most_active_field} experiencing the highest activity. There were {d_high_risk} high-risk events.**")
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Daily Detections", d_total)
        c2.metric("High Risk Intrusions", d_high_risk)
        c3.metric("Most Frequent Species", d_most_freq_animal)
        c4.metric("Most Active Field", d_most_active_field)
        
        if st.button("Generate AI Summary", key="daily_ai_summary"):
            with st.spinner("Generating AI Narrative..."):
                res = generate_gemini_summary(daily_df, "daily")
                st.info(res)

    st.markdown("---")

    # --- Section 4: Weekly Report ---
    st.subheader("📆 Weekly Report Summary")
    weekly_start = report_date - timedelta(days=7)
    weekly_df = df[(df['date'] > weekly_start) & (df['date'] <= report_date)]
    
    if weekly_df.empty:
        st.info("No detections recorded in the past 7 days.")
    else:
        w_total = len(weekly_df)
        w_peak_day = weekly_df['date'].value_counts().idxmax() if not weekly_df['date'].empty else "N/A"
        
        # Most dangerous animal (highest count of High threat, fallback to most common)
        if 'threat_level' in weekly_df.columns:
            high_threat_w = weekly_df[weekly_df['threat_level'] == 'High']
            if not high_threat_w.empty:
                w_danger_animal = high_threat_w['animal_name'].mode()[0]
            else:
                w_danger_animal = weekly_df['animal_name'].mode()[0]
        else:
            w_danger_animal = weekly_df['animal_name'].mode()[0] if not weekly_df['animal_name'].empty else "N/A"

        st.info(f"**This Week's Snapshot:** Total detections: {w_total} | Peak intrusion day: {w_peak_day} | Most dangerous species: {w_danger_animal}")
        
        if st.button("Generate AI Summary", key="weekly_ai_summary"):
            with st.spinner("Generating AI Narrative..."):
                res = generate_gemini_summary(weekly_df, "weekly")
                st.info(res)

    st.markdown("---")

    col_reports1, col_reports2 = st.columns(2)

    with col_reports1:
        # --- Section 5: Field Risk Report ---
        st.subheader("🌾 Field Risk Report")
        if 'field_id' in df.columns:
            field_stats = []
            for f_id, group in df.groupby('field_id'):
                hi_risk = len(group[group['threat_level'] == 'High']) if 'threat_level' in group.columns else 0
                last_time = group['datetime'].max().strftime('%Y-%m-%d %H:%M:%S')
                field_stats.append({
                    "Field ID": f_id,
                    "Total Intrusions": len(group),
                    "High Risk Detections": hi_risk,
                    "Last Intrusion Time": last_time
                })
            
            f_stats_df = pd.DataFrame(field_stats).sort_values(by="Total Intrusions", ascending=False)
            st.dataframe(f_stats_df, use_container_width=True, hide_index=True)
        else:
            st.write("Field data not present in logs.")

    with col_reports2:
        # --- Section 6: Camera Activity Report ---
        st.subheader("📷 Camera Activity Report")
        if 'camera_id' in df.columns:
            cam_stats = []
            for c_id, group in df.groupby('camera_id'):
                last_time = group['datetime'].max().strftime('%Y-%m-%d %H:%M:%S')
                cam_stats.append({
                    "Camera ID": c_id,
                    "Total Detections": len(group),
                    "Last Detection": last_time
                })
            
            c_stats_df = pd.DataFrame(cam_stats).sort_values(by="Total Detections", ascending=False)
            
            # Highlight most active camera
            if not c_stats_df.empty:
                top_cam = c_stats_df.iloc[0]['Camera ID']
                st.caption(f"🔥 Most Active Camera: **{top_cam}**")
                
            st.dataframe(c_stats_df, use_container_width=True, hide_index=True)
        else:
            st.write("Camera data not present in logs.")

    st.markdown("---")

    # --- Section 7: Generate Text Summary ---
    st.subheader("🧠 Automated AI Narrative")
    
    an_mode = df['animal_name'].mode()
    top_animal = an_mode[0] if not an_mode.empty else "Unknown"
    
    if top_animal != "Unknown":
        animal_pct = (len(df[df['animal_name'] == top_animal]) / len(df)) * 100
    else:
        animal_pct = 0.0
        
    hr_mode = df['hour'].mode()
    peak_hr = hr_mode[0] if not hr_mode.empty else 0
    
    f_mode = df['field_id'].mode() if 'field_id' in df.columns else []
    top_f = f_mode[0] if len(f_mode) > 0 else "Unknown"

    summary_text = f"Wildlife activity is highest between {peak_hr}:00 and {(peak_hr+1):00}. {top_animal} accounts for {animal_pct:.1f}% of all intrusions historically. Field {top_f} exhibits the highest sustained risk profile."
    
    st.success(summary_text)

    # --- Section 8: Export Report ---
    # We will export the full DataFrame behind the reports for the user
    st.markdown("---")
    st.subheader("📥 Export Data")
    csv_export = df.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="⬇️ Download Full Wildlife Report (CSV)",
        data=csv_export,
        file_name=f"wildlife_report_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv",
    )

    st.markdown("---")

    # --- Section 9: Visualization (Plotly) ---
    st.subheader("📊 Report Visualizations")
    v_col1, v_col2 = st.columns(2)
    
    with v_col1:
        # Animal Frequency Chart
        if 'animal_name' in df.columns:
            an_counts = df['animal_name'].value_counts().reset_index()
            an_counts.columns = ['Species', 'Count']
            fig_an = px.pie(an_counts, values='Count', names='Species', title="Animal Frequency Breakdown", hole=0.3)
            st.plotly_chart(fig_an, use_container_width=True)
            
    with v_col2:
        # Field Intrusion Chart
        if 'field_id' in df.columns:
            f_counts = df['field_id'].value_counts().reset_index()
            f_counts.columns = ['Field', 'Intrusions']
            fig_f = px.bar(f_counts, x='Field', y='Intrusions', title="Intrusions by Field", color='Intrusions', color_continuous_scale='Reds')
            st.plotly_chart(fig_f, use_container_width=True)

    # Daily Activity Trend
    st.markdown("**Daily Activity Trend (All time)**")
    date_counts = df.groupby('date').size().reset_index(name='Detections')
    fig_trend = px.line(date_counts, x='date', y='Detections', markers=True, title="Long-term Intrusion Trend")
    fig_trend.update_xaxes(title="Date")
    st.plotly_chart(fig_trend, use_container_width=True)

if __name__ == "__main__":
    show_reports()
