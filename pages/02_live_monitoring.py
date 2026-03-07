import streamlit as st
import cv2
import numpy as np
import tempfile
import pandas as pd
import os
import datetime
import threading
import time
from PIL import Image
from utils.model_loader import load_model
from utils.data_store import add_detection, clear_detection_history
from utils.threat_mapping import get_threat_level
from utils.system_data import load_cameras

try:
    import av
    from streamlit_webrtc import webrtc_streamer, VideoProcessorBase, WebRtcMode, RTCConfiguration
    WEBRTC_AVAILABLE = True
except ImportError:
    WEBRTC_AVAILABLE = False


st.set_page_config(page_title="Live Monitoring", page_icon="🎥", layout="wide")

def is_valid_detection(animal_name, confidence, base_threshold):
    threat = get_threat_level(animal_name)
    if threat == "High": return confidence >= base_threshold
    elif threat == "Medium": return confidence >= base_threshold + 0.05
    else: return confidence >= base_threshold + 0.10


class WebRTCProcessor:
    """Video logic processor for streamlit-webrtc"""
    def __init__(self):
        self.model = load_model("models/best.pt")
        self.frame_count = 0
        
        self.active_tracks = {}
        self.logged_tracks = set()
        
        # Thread-safe UI metrics
        self.lock = threading.Lock()
        self.current_active_ids = 0
        self.max_duration = 0.0
        self.high_risk_now = 0
        self.alert_active = False
        self.last_alert_str = ""
        self.total_ids_tracked = 0
        
        # External config overrides
        self.active_cam_id = "CAM-UNK"
        self.active_field_id = "FLD-UNK"
        self.active_field_name = "Default Zone"
        self.base_conf = 0.60
        self.tracking_enabled = True
        self.frame_skip = 5
        
    def recv(self, frame):
        try:
            img = frame.to_ndarray(format="bgr24")
            self.frame_count += 1
            
            if self.frame_count % self.frame_skip != 0:
                return av.VideoFrame.from_ndarray(img, format="bgr24")
                
            current_vid_time = self.frame_count / 30.0 # Approx 30 fps
            
            try:
                if self.tracking_enabled:
                    results = self.model.track(img, conf=0.15, persist=True)
                else:
                    results = self.model(img, conf=0.15)
            except Exception:
                results = self.model(img, conf=0.15)
                
            annotated_frame = img.copy()
            boxes = results[0].boxes
            
            current_active_ids_set = set()
            high_risk_now = 0
            alert_active = False
            last_alert_str = ""
            
            for box in boxes:
                cls_id = int(box.cls[0])
                if cls_id >= len(self.model.names): continue
                animal_name = self.model.names[cls_id]
                conf = float(box.conf[0])
                threat = get_threat_level(animal_name)
                
                is_valid = is_valid_detection(animal_name, conf, self.base_conf)
                coords = box.xyxy[0].cpu().numpy().astype(int)
                x1, y1, x2, y2 = coords
                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2
                track_id = int(box.id[0]) if (box.id is not None) else None
                
                if is_valid:
                    if threat == "High":
                        high_risk_now += 1
                        color = (0, 0, 255)
                        alert_active = True
                        last_alert_str = f"**{animal_name}** | Camera ID: {self.active_cam_id} | Field ID: {self.active_field_id}"
                    elif threat == "Medium": color = (0, 165, 255)
                    else: color = (0, 255, 0)
                    
                    thick = 3
                    display_label = f"{animal_name} | {conf:.2f}"
                    
                    if track_id is not None:
                        current_active_ids_set.add(track_id)
                        if track_id not in self.active_tracks:
                            self.active_tracks[track_id] = {
                                "animal": animal_name, "first_seen": current_vid_time,
                                "last_cx": cx, "last_cy": cy, "direction": "Static",
                                "highest_conf": conf, "threat": threat
                            }
                        else:
                            t_info = self.active_tracks[track_id]
                            if conf > t_info["highest_conf"]: t_info["highest_conf"] = conf
                            dx = cx - t_info["last_cx"]
                            dy = cy - t_info["last_cy"]
                            if abs(dx) > 2 or abs(dy) > 2:
                                if abs(dx) > abs(dy): t_info["direction"] = "East" if dx > 0 else "West"
                                else: t_info["direction"] = "South" if dy > 0 else "North"
                            t_info["last_cx"] = cx
                            t_info["last_cy"] = cy
                            
                        t_info = self.active_tracks[track_id]
                        duration = current_vid_time - t_info["first_seen"]
                        display_label = f"{animal_name} | ID: {track_id} | {conf:.2f} | {t_info['direction']}"
                        
                        if duration > 5.0 and track_id not in self.logged_tracks:
                            self.logged_tracks.add(track_id)
                            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            log_entry = {
                                "timestamp": ts, "animal_name": animal_name, "confidence": round(t_info["highest_conf"], 2),
                                "threat_level": threat, "source": "Live Webcam", "camera_id": self.active_cam_id,
                                "alert_status": "Unresolved", "tracking_id": track_id, "entry_time": t_info["first_seen"],
                                "duration_sec": round(duration, 2), "field_name": self.active_field_name,
                                "direction": t_info["direction"], "field_id": self.active_field_id
                            }
                            add_detection(
                                animal_name, round(t_info["highest_conf"], 2), threat, "Live Webcam", 
                                self.active_cam_id, "Unresolved", True, track_id, t_info["first_seen"], round(duration, 2), 
                                "WebRTC Stream", self.active_field_id, t_info["direction"]
                            )

                else:
                    color = (192, 192, 192)
                    thick = 1
                    display_label = f"{animal_name} {conf:.2f} (Filtered)"
                
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, thick)
                cv2.putText(annotated_frame, display_label, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                
            with self.lock:
                self.current_active_ids = len(current_active_ids_set)
                self.total_ids_tracked = len(self.active_tracks)
                m_dur = 0.0
                for _, t_data in self.active_tracks.items():
                    dur = current_vid_time - t_data["first_seen"]
                    if dur > m_dur: m_dur = dur
                self.max_duration = m_dur
                self.high_risk_now = high_risk_now
                self.alert_active = alert_active
                if alert_active: self.last_alert_str = last_alert_str
                
            return av.VideoFrame.from_ndarray(annotated_frame, format="bgr24")
        except Exception:
            # Fallback bare frame on crash to keep UI alive
            return frame


def process_stream(model, source, active_cam_id, active_field_id, active_field_name, source_type, stop_placeholder=None):
    st.write(f"Processing {source_type} stream...")
    col_vid, col_stats = st.columns([2.5, 1])
    with col_vid:
        st_frame = st.empty()
        
    with col_stats:
        st.subheader("Live Operations")
        with st.container(border=True):
            st_active = st.empty()
            st_total_ids = st.empty()
            st_longest = st.empty()
            st_highrisk = st.empty()
            
        st.subheader("Critical Alerts")
        st_alert = st.empty()

    stop_stream = False
    if stop_placeholder is not None:
        if stop_placeholder.button("⏹️ Stop Monitoring"):
            stop_stream = True

    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        st.error(f"Failed to open {source_type}. Try uploading a video instead. (Is your webcam securely connected?)")
        return

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps == 0 or fps is None or np.isnan(fps): fps = 30
    
    frame_skip = st.session_state.get('frame_skip', 5)
    tracking_enabled = st.session_state.get('tracking_enabled', True)
    
    frame_count = 0
    active_tracks = {}
    logged_tracks = set()
    video_detailed_log = []

    while cap.isOpened():
        if stop_stream: break
        ret, frame = cap.read()
        if not ret: break
        
        if frame_count % frame_skip == 0:
            current_vid_time = frame_count / fps
            try:
                if tracking_enabled:
                    results = model.track(frame, conf=0.15, persist=True)
                else:
                    results = model(frame, conf=0.15)
            except Exception:
                results = model(frame, conf=0.15)
                
            annotated_frame = frame.copy()
            boxes = results[0].boxes
            
            current_active_ids = set()
            high_risk_now = 0
            alert_active = False
            last_alert_str = ""
            
            for box in boxes:
                cls_id = int(box.cls[0])
                animal_name = model.names[cls_id]
                conf = float(box.conf[0])
                threat = get_threat_level(animal_name)
                
                base_conf = st.session_state.get('conf_threshold', 0.60)
                is_valid = is_valid_detection(animal_name, conf, base_conf)
                
                coords = box.xyxy[0].cpu().numpy().astype(int)
                x1, y1, x2, y2 = coords
                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2
                track_id = int(box.id[0]) if (box.id is not None) else None
                
                if is_valid:
                    if threat == "High":
                        high_risk_now += 1
                        color = (0, 0, 255)
                        alert_active = True
                        last_alert_str = f"**{animal_name}** | Camera ID: {active_cam_id} | Field ID: {active_field_id}"
                    elif threat == "Medium": color = (0, 165, 255)
                    else: color = (0, 255, 0)
                    
                    thick = 3
                    display_label = f"{animal_name} | {conf:.2f}"
                    
                    if track_id is not None:
                        current_active_ids.add(track_id)
                        if track_id not in active_tracks:
                            active_tracks[track_id] = {
                                "animal": animal_name, "first_seen": current_vid_time,
                                "last_cx": cx, "last_cy": cy, "direction": "Static",
                                "highest_conf": conf, "threat": threat
                            }
                        else:
                            t_info = active_tracks[track_id]
                            if conf > t_info["highest_conf"]: t_info["highest_conf"] = conf
                            dx = cx - t_info["last_cx"]
                            dy = cy - t_info["last_cy"]
                            if abs(dx) > 2 or abs(dy) > 2:
                                if abs(dx) > abs(dy): t_info["direction"] = "East" if dx > 0 else "West"
                                else: t_info["direction"] = "South" if dy > 0 else "North"
                            t_info["last_cx"] = cx
                            t_info["last_cy"] = cy
                            
                        t_info = active_tracks[track_id]
                        duration = current_vid_time - t_info["first_seen"]
                        display_label = f"{animal_name} | ID: {track_id} | {conf:.2f} | {t_info['direction']}"
                        
                        if duration > 5.0 and track_id not in logged_tracks:
                            logged_tracks.add(track_id)
                            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            log_entry = {
                                "timestamp": ts, "animal_name": animal_name, "confidence": round(t_info["highest_conf"], 2),
                                "threat_level": threat, "source": source_type, "camera_id": active_cam_id,
                                "alert_status": "Unresolved", "tracking_id": track_id, "entry_time": t_info["first_seen"],
                                "duration_sec": round(duration, 2), "field_name": active_field_name,
                                "direction": t_info["direction"], "field_id": active_field_id
                            }
                            add_detection(
                                animal_name, round(t_info["highest_conf"], 2), threat, source_type, 
                                active_cam_id, "Unresolved", True, track_id, t_info["first_seen"], round(duration, 2), 
                                "Video Stream", active_field_id, t_info["direction"]
                            )
                            video_detailed_log.append(log_entry)
                else:
                    color = (192, 192, 192)
                    thick = 1
                    display_label = f"{animal_name} {conf:.2f} (Filtered)"
                
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, thick)
                cv2.putText(annotated_frame, display_label, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                
            annotated_rgb = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
            st_frame.image(annotated_rgb, caption=f"Active Stream: {source_type}", channels="RGB", use_container_width=True)
            
            if alert_active: st_alert.error(f"🚨 **High Risk Animal Detected!**\n{last_alert_str}")
            else: st_alert.success("✔️ No High Risk Intrusions currently tracked.")
            
            max_duration = 0.0
            for _, t_data in active_tracks.items():
                track_dur = current_vid_time - t_data["first_seen"]
                if track_dur > max_duration: max_duration = track_dur
                
            st_active.metric("Active Animals", len(current_active_ids))
            st_total_ids.metric("Total IDs Tracked", len(active_tracks))
            st_longest.metric("Longest Intrusion Duration", f"{max_duration:.1f} sec")
            st_highrisk.metric("High Risks Targets in Frame", high_risk_now, delta="Critical" if high_risk_now > 0 else "Clear", delta_color="inverse")
            
        frame_count += 1
    
    cap.release()
    st_frame.empty()
    st.markdown("---")
    st.subheader("📋 Session Tracked Events")
    if video_detailed_log:
        st.dataframe(pd.DataFrame(video_detailed_log), use_container_width=True)
    else:
        st.write("No tracked events met the saving thresholds during this session.")


def show_live_detection():
    st.title("🎥 Live Wildlife Monitoring & Tracking")
    st.write("Monitor live fields using AI-powered object detection and tracking.")
    st.markdown("---")

    col_btn1, col_btn2 = st.columns([1, 8])
    with col_btn1:
        if st.button("🗑️ Clear History"):
            if clear_detection_history(): st.success("Cleared.")

    camera_mode = st.selectbox(
        "Camera Source Mode:",
        ["Upload Image", "Upload Video", "Live Webcam"]
    )

    model = load_model("models/best.pt")
    base_conf = st.session_state.get('conf_threshold', 0.60)
    st.caption(f"Current Base Confidence Threshold: **{base_conf}** (Adjust in System Settings)")

    cameras_df = load_cameras()
    active_cam_id = "CAM-UNK"
    active_field_id = "FLD-UNK"
    active_field_name = "Default Zone"
    
    if not cameras_df.empty:
        cam_opts = {row['camera_name']: row for _, row in cameras_df.iterrows()}
        sel_cam = st.selectbox("Select IoT Camera Target:", options=list(cam_opts.keys()))
        c_data = cam_opts[sel_cam]
        active_cam_id = c_data['camera_id']
        active_field_id = c_data['field_id']
        active_field_name = "IoT Assigned Field"
    else:
        st.info("No registered IoT Cameras found. Using default mapping.")

    st.markdown("---")

    if camera_mode == "Upload Image":
        uploaded_file = st.file_uploader("Choose an image...", type=["jpg", "jpeg", "png"])
        if uploaded_file is not None:
            c1, c2 = st.columns(2)
            with c1:
                st.subheader("Original Image")
                image = Image.open(uploaded_file)
                st.image(image, use_container_width=True)
            if st.button("Run Detection"):
                if model is None:
                    st.error("Model not loaded.")
                else:
                    with st.spinner("Analyzing..."):
                        img_array = np.array(image)
                        results = model(img_array, conf=0.15) 
                        annotated_img = img_array.copy()
                        total_found = 0
                        saved_count = 0
                        boxes = results[0].boxes
                        valid_detections_list = []

                        for box in boxes:
                            total_found += 1
                            cls_id = int(box.cls[0])
                            animal_name = model.names[cls_id]
                            conf = float(box.conf[0])
                            threat = get_threat_level(animal_name)
                            is_valid = is_valid_detection(animal_name, conf, 0.40)
                            coords = box.xyxy[0].cpu().numpy().astype(int)
                            x1, y1, x2, y2 = coords
                            
                            if is_valid:
                                color = (0, 0, 255) if threat == "High" else (0, 165, 255) if threat == "Medium" else (0, 255, 0)
                                thickness = 4
                                saved_count += 1
                                valid_detections_list.append((animal_name, conf, threat))
                                add_detection(
                                    animal_name, round(conf, 2), threat, "Image Upload", 
                                    active_cam_id, "Unresolved", False, 0, None, 0.0, 
                                    "Manual Upload", active_field_id, "Static"
                                )
                            else:
                                color = (192, 192, 192)
                                thickness = 2
                            
                            cv2.rectangle(annotated_img, (x1, y1), (x2, y2), color, thickness)
                            label = f"{animal_name} {conf:.2f}"
                            cv2.putText(annotated_img, label, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

                        with c2:
                            st.subheader("Filtered Results")
                            st.image(annotated_img, use_container_width=True)
                            
                        st.markdown("---")
                        st.subheader("📊 Detection Details")
                        if saved_count > 0:
                            st.success(f"Saved {saved_count} valid detections.")
                            det_details = []
                            current_ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            for d_name, d_conf, d_threat in valid_detections_list:
                                det_details.append({
                                    "Detected Animal": d_name,
                                    "Confidence": f"{d_conf:.2f}",
                                    "Threat Level": d_threat,
                                    "Time": current_ts,
                                    "Camera": active_cam_id,
                                    "Field": active_field_id
                                })
                            st.dataframe(det_details, use_container_width=True)
                        elif total_found > 0:
                            st.warning(f"Found {total_found} objects, but all were below confidence thresholds.")
                        else:
                            st.info("No objects detected by model.")

    elif camera_mode == "Upload Video":
        uploaded_video = st.file_uploader("Choose a video...", type=["mp4", "avi", "mov"])
        if uploaded_video is not None:
            tfile = tempfile.NamedTemporaryFile(delete=False)
            tfile.write(uploaded_video.read())
            video_path = tfile.name
            st.video(uploaded_video)
            
            if st.button("Run Live Monitoring", type="primary"):
                if model is None: st.error("Model not loaded.")
                else: process_stream(model, video_path, active_cam_id, active_field_id, active_field_name, "Video Upload")
                    
    elif camera_mode == "Live Webcam":
        st.write("Live Webcam Capture via Browser Integration")
        
        if not WEBRTC_AVAILABLE:
            st.error("WebRTC webcam support not installed. Please run: `pip install streamlit-webrtc`")
            st.warning("Automatically falling back to static processing. Please upload a video instead.")
            return
            
        col_vid, col_stats = st.columns([2.5, 1])
        
        with col_vid:
            st.info("📌 **Webcam will start automatically when permission is granted.**")
            try:
                ctx = webrtc_streamer(
                    key="wildlife-camera",
                    mode=WebRtcMode.SENDRECV,
                    video_processor_factory=WebRTCProcessor,
                    media_stream_constraints={
                        "video": {
                            "facingMode": "user"
                        },
                        "audio": False
                    },
                    async_processing=True
                )
            except Exception as e:
                st.error(f"Webcam initialization failed. Please upload a video instead. ({e})")
                st.warning("No webcam detected. Please check camera permissions.")
                ctx = None
        
        with col_stats:
            st.subheader("Live Operations")
            with st.container(border=True):
                st_active = st.empty()
                st_total_ids = st.empty()
                st_longest = st.empty()
                st_highrisk = st.empty()
                
            st.subheader("Critical Alerts")
            st_alert = st.empty()
            
        if ctx and ctx.video_processor:
            # Sync context settings
            ctx.video_processor.active_cam_id = active_cam_id
            ctx.video_processor.active_field_id = active_field_id
            ctx.video_processor.active_field_name = active_field_name
            ctx.video_processor.base_conf = base_conf
            ctx.video_processor.tracking_enabled = st.session_state.get('tracking_enabled', True)
            ctx.video_processor.frame_skip = st.session_state.get('frame_skip', 5)
            
            # Non-blocking poll loop to stream analytics out of the separate WebRTC thread into Streamlit UI
            while ctx.state.playing:
                with ctx.video_processor.lock:
                    a_ids = ctx.video_processor.current_active_ids
                    t_ids = ctx.video_processor.total_ids_tracked
                    m_dur = ctx.video_processor.max_duration
                    hr_now = ctx.video_processor.high_risk_now
                    a_act = ctx.video_processor.alert_active
                    a_str = ctx.video_processor.last_alert_str
                
                st_active.metric("Active Animals", a_ids)
                st_total_ids.metric("Total IDs Tracked", t_ids)
                st_longest.metric("Longest Detection Duration", f"{m_dur:.1f} sec")
                st_highrisk.metric("High Risks Targets in Frame", hr_now, delta="Critical" if hr_now > 0 else "Clear", delta_color="inverse")
                
                if a_act: st_alert.error(f"⚠️ **High Risk Wildlife Detected!**\n{a_str}")
                else: st_alert.success("✔️ No High Risk Intrusions currently tracked.")
                
                time.sleep(0.5)

if __name__ == "__main__":
    show_live_detection()
