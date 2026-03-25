import streamlit as st
import pandas as pd
from utils.system_data import load_detection_logs, load_fields, load_cameras

st.set_page_config(page_title="AI Farm Assistant", page_icon="🤖", layout="wide")

def process_question(question, d_df, f_df, c_df):
    from groq import Groq
    import json
    from config import GROQ_API_KEY
    
    if not GROQ_API_KEY:
        return "GROQ_API_KEY not set. Get your free key at console.groq.com and add to .env"
    
    # Build data summary to pass as context
    summary = {}
    if not d_df.empty:
        summary["total_detections"] = len(d_df)
        summary["species"] = d_df["animal_name"].value_counts().head(5).to_dict() if "animal_name" in d_df.columns else {}
        summary["threat_counts"] = d_df["threat_level"].value_counts().to_dict() if "threat_level" in d_df.columns else {}
        summary["most_active_field"] = d_df["field_id"].mode()[0] if "field_id" in d_df.columns and not d_df.empty else "Unknown"
        if "timestamp" in d_df.columns:
            d_df["_dt"] = pd.to_datetime(d_df["timestamp"], errors="coerce")
            peak = d_df["_dt"].dt.hour.mode()
            summary["peak_hour"] = int(peak[0]) if not peak.empty else 0
    
    client = Groq(api_key=GROQ_API_KEY)
    
    system_prompt = """You are AgroShield's farm wildlife intelligence assistant.
You help farmers understand wildlife intrusion data and protect their crops.
Always answer using the specific numbers from the farm data provided.
Be concise, practical, and focus on actionable advice.
If data is insufficient, say so clearly."""
    
    user_message = f"""Farm data summary:
{json.dumps(summary, indent=2)}

Fields registered: {len(f_df)} | Cameras: {len(c_df)}

Farmer's question: {question}"""
    
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            max_tokens=400,
            temperature=0.3
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Assistant temporarily unavailable: {str(e)}"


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
        st.session_state.messages.append({"role": "user", "content": user_query})
        response = process_question(user_query, d_df, f_df, c_df)
        st.session_state.messages.append({"role": "assistant", "content": response})
        st.rerun()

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
