import streamlit as st
from ultralytics import YOLO
import os

@st.cache_resource
def load_model(model_path):
    """
    Loads the YOLO model from the specified path.
    Uses st.cache_resource to avoid reloading on every run.
    """
    if not os.path.exists(model_path):
        st.error(f"Model file not found at: {model_path}")
        st.warning("Please ensure 'best.pt' is placed in the 'models/' directory.")
        return None
    
    try:
        model = YOLO(model_path)
        return model
    except Exception as e:
        st.error(f"Error loading model: {e}")
        return None
