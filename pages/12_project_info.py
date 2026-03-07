import streamlit as st

st.set_page_config(page_title="Project Information", page_icon="ℹ️", layout="wide")

def show_project_info():
    # --- Section 1: Page Header ---
    st.title("ℹ️ AgroShield System Architecture")
    st.subheader("AI-powered wildlife monitoring for agricultural protection")
    st.markdown("---")

    # --- Section 2: Project Overview ---
    st.header("Project Overview")
    st.write("""
    The AgroShield system uses computer vision and artificial intelligence to monitor wildlife activity in agricultural fields and prevent crop damage.

    The platform analyzes camera footage using a trained YOLO deep learning model to detect animals entering farm areas.

    Detected events are tracked, logged, analyzed, and visualized through a centralized monitoring dashboard.
    """)
    st.markdown("---")

    # --- Section 3: System Architecture ---
    st.header("System Architecture")
    st.write("**Workflow Pipeline:**")
    st.markdown("""
    **Camera Device**  
    ↓  
    **Video Stream**  
    ↓  
    **AI Detection (YOLOv8)**  
    ↓  
    **Animal Tracking (ByteTrack)**  
    ↓  
    **Threat Classification**  
    ↓  
    **Event Logging**  
    ↓  
    **Analytics & Prediction**  
    ↓  
    **Farmer Alerts & Reports**
    """)
    st.markdown("---")

    # --- Section 4: AI Model Information ---
    col_model, col_animals = st.columns(2)
    with col_model:
        st.header("AI Model Information")
        st.markdown("""
        * **Model Type:** YOLOv8  
        * **Purpose:** Wildlife detection  
        * **Training Dataset:** Custom wildlife dataset  
        * **Framework:** Ultralytics YOLO  
        """)
    with col_animals:
        st.header("Detected Species")
        st.write("The model detects animals such as:")
        st.markdown("""
        * Wild Boar
        * Deer
        * Monkey
        * Elephant
        """)
    st.markdown("---")

    # --- Section 5: IoT Integration Explanation ---
    st.header("IoT Integration")
    st.write("""
    Each farm field is registered in the system with GPS coordinates.

    Monitoring cameras are installed near these fields and mapped to their locations.

    When wildlife is detected in the camera feed, the system automatically records which camera detected the animal and associates the event with the corresponding field.

    This allows farmers to monitor wildlife activity across multiple farm areas.
    """)
    st.markdown("---")

    # --- Section 6, 7 & 8: Features, Tech, Future ---
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.header("Platform Features")
        st.markdown("""
        * Real-time wildlife detection
        * Animal tracking across frames
        * Field-based monitoring
        * Wildlife intrusion alerts
        * Historical detection analysis
        * Intrusion prediction
        * AI farm assistant
        * Automated wildlife reports
        """)
        
    with col2:
        st.header("Technologies Used")
        st.markdown("""
        * Python
        * Streamlit
        * YOLOv8
        * OpenCV
        * Pandas
        * Plotly
        * ByteTrack
        """)
        
    with col3:
        st.header("Future Improvements")
        st.markdown("""
        * Real IoT camera integration
        * Drone-based wildlife monitoring
        * Mobile alert notifications
        * Automated deterrent systems
        """)

if __name__ == "__main__":
    show_project_info()
