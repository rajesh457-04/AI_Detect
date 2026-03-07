import streamlit as st

st.set_page_config(page_title="System Configuration", page_icon="⚙️", layout="wide")

def init_settings():
    """Initialize system configuration parameters in session state."""
    defaults = {
        "conf_threshold": 0.25,
        "frame_skip": 5,
        "high_risk_duration": 10,
        "tracking_enabled": True
    }
    
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

def reset_settings():
    """Reset configuration to factory defaults."""
    st.session_state["conf_threshold"] = 0.25
    st.session_state["frame_skip"] = 5
    st.session_state["high_risk_duration"] = 10
    st.session_state["tracking_enabled"] = True

def show_settings():
    init_settings()
    
    # --- Section 1: Page Header ---
    st.title("⚙️ System Configuration")
    st.subheader("Adjust detection and monitoring system settings")
    st.markdown("---")

    # Layout config split into two columns
    col1, col2 = st.columns(2)

    with col1:
        # --- Section 2: Detection Settings ---
        st.subheader("🎯 Detection Settings")
        with st.container(border=True):
            st.markdown("**Detection Confidence Threshold**")
            st.session_state.conf_threshold = st.slider(
                "Minimum confidence score to log an intrusion", 
                min_value=0.1, max_value=1.0, 
                value=float(st.session_state.conf_threshold), 
                step=0.05
            )
            st.caption("Higher value → fewer false positives. Lower value → more detections.")

        # --- Section 3: Frame Processing Settings ---
        st.subheader("🎞️ Frame Processing Settings")
        with st.container(border=True):
            st.markdown("**Frame Skip Value**")
            st.session_state.frame_skip = st.slider(
                "Number of frames to skip between ML inferences", 
                min_value=1, max_value=10, 
                value=int(st.session_state.frame_skip), 
                step=1
            )
            st.caption("Lower value → smoother tracking. Higher value → better system performance.")

    with col2:
        # --- Section 5: Tracking Settings ---
        st.subheader("📍 Tracking Settings")
        with st.container(border=True):
            st.markdown("**Object Tracking Configuration**")
            st.write("Tracking Algorithm: **ByteTrack (Default)**")
            st.session_state.tracking_enabled = st.toggle(
                "Enable Animal Tracking", 
                value=bool(st.session_state.tracking_enabled)
            )
            st.caption("Cross-frame tracking maps animal duration and paths across the camera feed.")
            
        # --- Section 4: Alert Thresholds ---
        st.subheader("🚨 Alert Thresholds")
        with st.container(border=True):
            st.markdown("**High Risk Duration Threshold (seconds)**")
            st.session_state.high_risk_duration = st.slider(
                "Seconds an animal must remain in field to trigger a critical alert", 
                min_value=5, max_value=30, 
                value=int(st.session_state.high_risk_duration), 
                step=1
            )
            st.caption("Animals staying longer than this threshold automatically trigger warning sequences.")

    st.markdown("---")

    # --- Section 6: System Status Panel ---
    st.subheader("📊 System Status")
    status_c1, status_c2, status_c3 = st.columns(3)
    
    with status_c1:
        st.metric("Model Status", "Loaded ✅")
    with status_c2:
        st.metric("Detection Engine Status", "Active 🟢")
    with status_c3:
        tracking_status = "Active 🟢" if st.session_state.tracking_enabled else "Inactive 🔴"
        st.metric("Tracking Engine Status", tracking_status)

    st.markdown("---")

    # --- Section 7 & 8: Save and Reset Settings ---
    action_1, action_2 = st.columns([1, 6])
    
    with action_1:
        if st.button("Save Configuration", type="primary"):
            st.success("Configuration successfully saved to active session memory!")
            
    with action_2:
        if st.button("Reset to Default Settings"):
            reset_settings()
            st.rerun()

if __name__ == "__main__":
    show_settings()
