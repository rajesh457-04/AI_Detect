import streamlit as st
import pandas as pd
import plotly.express as px
from utils.db import get_all_detections
from utils.species_profiles import get_profile, is_off_schedule

st.set_page_config(page_title="AI Intelligence", page_icon="🧠", layout="wide")

def show_intelligence():
    st.title("🧠 AI Wildlife Intelligence")
    st.subheader("Behavior analysis of detected wildlife")
    st.markdown("---")

    df = get_all_detections()

    if df.empty:
        st.info("No wildlife detection data available yet.")
        return

    # Prepare common data
    if 'timestamp' in df.columns:
        df['timestamp_dt'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df['hour'] = df['timestamp_dt'].dt.hour
    
    # Check if we have tracking columns
    has_duration = 'duration_sec' in df.columns
    has_direction = 'direction' in df.columns

    # Section 2 - Species Intelligence
    st.subheader("Species Intelligence")
    col2a, col2b, col2c = st.columns(3)
    
    most_species = df['animal_name'].mode()[0] if not df['animal_name'].mode().empty else "N/A"
    
    high_risk_df = df[df.get('threat_level', pd.Series()) == 'High']
    high_risk_freq = high_risk_df['animal_name'].mode()[0] if not high_risk_df.empty and not high_risk_df['animal_name'].mode().empty else "None"

    longest_avg_species = "N/A"
    if has_duration:
        valid_duration = df.dropna(subset=['duration_sec'])
        if not valid_duration.empty:
            avg_durations = valid_duration.groupby('animal_name')['duration_sec'].mean()
            if not avg_durations.empty:
                longest_avg_species = avg_durations.idxmax()
                
    with col2a:
        st.metric("Most Detected Species", most_species)
    with col2b:
        st.metric("High-Risk Species Frequency", high_risk_freq, delta="Critical" if high_risk_freq != "None" else "Safe", delta_color="inverse")
    with col2c:
        st.metric("Species w/ Longest Avg Duration", longest_avg_species)

    st.markdown("#### Species Frequency Distribution")
    if 'animal_name' in df.columns:
        species_counts = df['animal_name'].value_counts().reset_index()
        species_counts.columns = ['Species', 'Count']
        fig2 = px.bar(species_counts, x='Species', y='Count', color='Species', title="Detection Frequency by Species")
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("---")

    # Section 3 - Activity Time Analysis
    st.subheader("Activity Time Analysis")
    if 'hour' in df.columns and not df['hour'].isnull().all():
        valid_hours = df.dropna(subset=['hour'])
        peak_hour = int(valid_hours['hour'].mode()[0]) if not valid_hours.empty and not valid_hours['hour'].mode().empty else 0
        peak_formatted = f"{peak_hour:02d}:00 - {(peak_hour+1):02d}:00"
        
        # Calculate active window 
        active_min = int(valid_hours['hour'].min())
        active_max = int(valid_hours['hour'].max())
        window_formatted = f"{active_min:02d}:00 to {active_max:02d}:00"
        
        c3a, c3b = st.columns(2)
        with c3a:
            st.metric("Peak Intrusion Hour", peak_formatted)
        with c3b:
            st.metric("Active Wildlife Time Window", window_formatted)
            
        st.markdown("#### Intrusions by Hour")
        hour_counts = valid_hours['hour'].value_counts().sort_index().reset_index()
        hour_counts.columns = ['Hour', 'Intrusions']
        # Ensure all 24 hours exist
        all_hours = pd.DataFrame({'Hour': range(24)})
        hour_counts = all_hours.merge(hour_counts, on='Hour', how='left').fillna(0)
        
        fig3 = px.line(hour_counts, x='Hour', y='Intrusions', markers=True, title="Activity Volume over 24 Hours")
        fig3.update_xaxes(dtick=1)
        st.plotly_chart(fig3, use_container_width=True)
    else:
        st.info("Time data is incomplete.")

    st.markdown("---")

    # Section 4 - Movement Intelligence
    st.subheader("Movement Intelligence")
    if has_direction:
        valid_dir = df.dropna(subset=['direction'])
        if not valid_dir.empty:
            dir_counts = valid_dir['direction'].value_counts()
            most_common_dir = dir_counts.idxmax() if not dir_counts.empty else "N/A"
            
            st.metric("Most Common Entry Direction", most_common_dir)
            
            st.markdown("#### Movement Direction Distribution")
            dir_df = dir_counts.reset_index()
            dir_df.columns = ['Direction', 'Count']
            
            fig4 = px.pie(dir_df, values='Count', names='Direction', title="Entry Direction Breakdown", hole=0.4)
            st.plotly_chart(fig4, use_container_width=True)
        else:
            st.info("Insufficient direction data collected yet.")
    else:
        st.info("Tracking module hasn't recorded direction data yet.")

    st.markdown("---")

    # Section 5 - Duration Analysis
    st.subheader("Duration Analysis")
    if has_duration:
        valid_dur = df.dropna(subset=['duration_sec'])
        if not valid_dur.empty:
            avg_dur = valid_dur['duration_sec'].mean()
            max_dur = valid_dur['duration_sec'].max()
            
            c5a, c5b = st.columns(2)
            with c5a:
                st.metric("Average Time Animals Stay in Field", f"{avg_dur:.1f} sec")
            with c5b:
                st.metric("Longest Recorded Intrusion", f"{max_dur:.1f} sec", delta="Attention Needed", delta_color="inverse")
                
            st.markdown("#### Top 5 Longest Intrusion Events")
            top_5 = valid_dur.nlargest(5, 'duration_sec')
            # Extract relevant info
            display_cols = ['animal_name']
            if 'direction' in df.columns: display_cols.append('direction')
            if 'threat_level' in df.columns: display_cols.append('threat_level')
            if 'timestamp' in df.columns: display_cols.append('timestamp')
            display_cols.append('duration_sec')
            
            st.dataframe(top_5[display_cols], use_container_width=True, hide_index=True)
        else:
            st.info("Insufficient duration data recorded.")
    else:
        st.info("Tracking module hasn't recorded duration data.")

    st.markdown("---")

    # Section 6 - Risk Analysis
    st.subheader("Risk Analysis")
    if 'threat_level' in df.columns:
        threat_counts = df['threat_level'].value_counts()
        high = threat_counts.get("High", 0)
        medium = threat_counts.get("Medium", 0)
        low = threat_counts.get("Low", 0)
        
        c6a, c6b, c6c = st.columns(3)
        with c6a:
            st.metric("Total High Risk", high)
        with c6b:
            st.metric("Total Medium Risk", medium)
        with c6c:
            st.metric("Total Low Risk", low)
            
        st.markdown("#### Risk Distribution")
        risk_df = threat_counts.reset_index()
        risk_df.columns = ['Risk Level', 'Total Alerts']
        # Map colors
        color_map = {"High": "red", "Medium": "orange", "Low": "green"}
        fig6 = px.bar(risk_df, x='Risk Level', y='Total Alerts', color='Risk Level', 
                      color_discrete_map=color_map, title="Threat Classification Breakdown")
        st.plotly_chart(fig6, use_container_width=True)

    st.markdown("---")

    # Section 7 - AI Insights Panel
    st.subheader("AI Insights")
    with st.expander("🤖 AI Generated Insights", expanded=True):
        st.markdown(f"- **{most_species.capitalize()}** is the most frequent intruder.")
        
        profile = get_profile(most_species)
        st.info(f"🛡️ **Deterrent Recommendation for {most_species.capitalize()}:** {profile.get('deterrent', 'Unknown')}  \n**Typical Group Size:** {profile.get('typical_group', 'Unknown')}")
        
        if 'animal_name' in df.columns and 'hour' in df.columns and not df.empty:
            valid_rows = df.dropna(subset=['animal_name', 'hour'])
            off_sched_count = sum(valid_rows.apply(lambda r: is_off_schedule(r['animal_name'], int(r['hour'])), axis=1))
            st.metric("Off-Schedule Detections", off_sched_count, delta="Elevated Threat", delta_color="inverse")

        
        if 'hour' in df.columns and not df.empty:
            valid_hours_2 = df.dropna(subset=['hour'])
            if not valid_hours_2.empty:
                peak_h = int(valid_hours_2['hour'].mode()[0])
                am_pm = "AM" if peak_h < 12 else "PM"
                p_12 = peak_h if peak_h <= 12 else peak_h - 12
                if p_12 == 0: p_12 = 12
                
                peak_next = peak_h + 2
                if peak_next >= 24: peak_next -= 24
                n_12 = peak_next if peak_next <= 12 else peak_next - 12
                if n_12 == 0: n_12 = 12
                n_am_pm = "AM" if peak_next < 12 else "PM"
                
                st.markdown(f"- Most wildlife intrusions occur heavily between **{p_12} {am_pm}** and **{n_12} {n_am_pm}**.")
            
        if has_direction and not df['direction'].dropna().empty:
            common_dir = df['direction'].mode()[0]
            st.markdown(f"- The **{common_dir} boundary** is structurally the most common entry direction and requires fortification.")
            
        if has_duration and not df['duration_sec'].dropna().empty:
            avg_dur = df['duration_sec'].mean()
            st.markdown(f"- On average, a detected animal persists inside the perimeter for **{avg_dur:.1f} seconds** before leaving or breaking line of sight.")

if __name__ == "__main__":
    show_intelligence()
