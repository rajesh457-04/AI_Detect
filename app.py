import streamlit as st

# Page Configuration
st.set_page_config(
    page_title="AI Wildlife Protection",
    page_icon="🌿",
    layout="wide"
)

st.title("🌿 AI Wildlife Detection & Management System")
st.subheader("Agricultural Protection Project")

st.markdown("""
### Welcome to the System
This system leverages Artificial Intelligence to detect wildlife in real-time, helping to protect agricultural fields and prevent human-wildlife conflict.

### Features
- **Live Detection**: Real-time monitoring using YOLO models.
- **Alerts**: Instant notifications for detected threats.
- **Analytics**: Historical data and trend analysis.
- **Field Management**: Manage camera locations and field zones.

### Getting Started
Use the sidebar navigation to access different modules of the system.
""")

st.info("System Ready. Please check 'System Settings' to configure parameters.")
