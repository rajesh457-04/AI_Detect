import streamlit as st
import pandas as pd
from utils.system_data import load_detection_logs, load_fields, load_cameras

st.set_page_config(page_title="AI Farm Assistant", page_icon="🤖", layout="wide")

def process_question(question, d_df, f_df, c_df):
    question = question.lower()
    
    if "animal" in question or "species" in question or "common" in question:
        if not d_df.empty and 'animal_name' in d_df.columns:
            most_freq = d_df['animal_name'].mode()
            if not most_freq.empty:
                return f"Based on historical telemetry, **{most_freq[0]}** is the most frequent species detected across your farm."
        return "I couldn't find enough wildlife data to determine the most common animal."

    elif "field" in question or "dangerous" in question or "risk" in question:
        if not d_df.empty and 'field_id' in d_df.columns:
            field_counts = d_df['field_id'].value_counts()
            if not field_counts.empty:
                top_field_id = field_counts.idxmax()
                # Map field_id to name if possible
                f_name = top_field_id
                if not f_df.empty and 'field_id' in f_df.columns:
                    match_f = f_df[f_df['field_id'] == top_field_id]
                    if not match_f.empty:
                        f_name = f"{match_f.iloc[0]['field_name']} ({top_field_id})"
                return f"**Field {f_name}** currently holds the highest volume of wildlife intrusion events."
        return "I don't have enough data to identify the most dangerous field zone."

    elif "camera" in question or "active" in question or "detect" in question:
        if not d_df.empty and 'camera_id' in d_df.columns:
            cam_counts = d_df['camera_id'].value_counts()
            if not cam_counts.empty:
                top_cam_id = cam_counts.idxmax()
                # Map camera_id to name if possible
                c_name = top_cam_id
                if not c_df.empty and 'camera_id' in c_df.columns:
                    match_c = c_df[c_df['camera_id'] == top_cam_id]
                    if not match_c.empty:
                        c_name = f"{match_c.iloc[0]['camera_name']} ({top_cam_id})"
                return f"**Camera {c_name}** has processed the highest number of continuous detection triggers."
        return "I can't determine the most active IoT camera from the current logs."

    elif "time" in question or "when" in question or "hour" in question or "peak" in question:
        if not d_df.empty and 'timestamp' in d_df.columns:
            d_df['datetime'] = pd.to_datetime(d_df['timestamp'], errors='coerce')
            d_df_clean = d_df.dropna(subset=['datetime'])
            if not d_df_clean.empty:
                peak_hour = d_df_clean['datetime'].dt.hour.mode()[0]
                return f"Historical activity graphs indicate a peak intrusion window between **{peak_hour:02d}:00 and {(peak_hour+1):02d}:00**."
        return "Detections lack accurate timestamp data to compute a peak intrusion hour."

    else:
        return "I specialize in querying Farm Intrusion telemetry. Try asking about 'animals', 'fields', 'cameras', or 'time'!"


def show_assistant():
    st.title("🤖 AI Farm Assistant")
    st.subheader("Ask questions about wildlife activity in your farm")
    st.markdown("---")

    # --- Section 3: Load Detection Data ---
    d_df = load_detection_logs()
    f_df = load_fields()
    c_df = load_cameras()

    if d_df.empty:
        st.warning("Assistant needs wildlife detection data to answer computational questions.")
        st.stop()

    # --- Section 8: Conversation History Setup ---
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Hello! I am AgroShield's AI query engine. How can I help you analyze the farm telemetry today?"}
        ]

    # --- Section 6: Display AI Response & History ---
    # Render previous messages securely from session history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # --- Section 2: Chat Interface ---
    user_query = st.chat_input("Ask about your farm activity...")

    if user_query:
        # Display user message
        st.session_state.messages.append({"role": "user", "content": user_query})
        with st.chat_message("user"):
            st.markdown(user_query)

        # Generate & Display Assistant Response
        with st.chat_message("assistant"):
            response = process_question(user_query, d_df, f_df, c_df)
            st.success(response)
        st.session_state.messages.append({"role": "assistant", "content": response})

    st.markdown("---")

    # --- Section 7: Suggested Questions Panel ---
    st.write("💡 **Suggested Questions:**")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.info("Which animal appears most?")
    with c2:
        st.info("Which field has highest risk?")
    with c3:
        st.info("Which camera detects most?")
    with c4:
        st.info("When is the peak intrusion time?")

if __name__ == "__main__":
    show_assistant()
