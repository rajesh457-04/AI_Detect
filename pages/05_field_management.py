import streamlit as st
import pandas as pd
from utils.data_store import (
    add_field, update_field, delete_field,
    add_camera, update_camera_status, delete_camera
)
from utils.system_data import load_fields, load_cameras, load_detection_logs

st.set_page_config(page_title="Field & IoT Management", page_icon="🌾", layout="wide")

def ensure_schemas(fields_df, cameras_df):
    # Field Schema Validation
    required_f_cols = ["field_id", "field_name", "crop_type", "area_size", "latitude", "longitude", "status"]
    if fields_df.empty:
        fields_df = pd.DataFrame(columns=required_f_cols)
        fields_df.to_csv("fields.csv", index=False)
    else:
        missing_f = [c for c in required_f_cols if c not in fields_df.columns]
        if missing_f:
            for col in missing_f:
                if col == "field_name": fields_df["field_name"] = fields_df.get("location_name", "Unknown Field")
                elif col == "crop_type": fields_df["crop_type"] = "Mixed Crop"
                elif col == "area_size": fields_df["area_size"] = 10.0
                elif col == "latitude": fields_df["latitude"] = 41.8781
                elif col == "longitude": fields_df["longitude"] = -87.6298
                elif col == "status": fields_df["status"] = "Active"
                elif col == "field_id": fields_df["field_id"] = [f"FLD-{(i+1):03d}" for i in range(len(fields_df))]
            fields_df.to_csv("fields.csv", index=False)
            st.warning("⚠️ fields.csv schema auto-corrected.")

    # Camera Schema Validation
    required_c_cols = ["camera_id", "camera_name", "field_id", "latitude", "longitude", "status"]
    if cameras_df.empty:
        cameras_df = pd.DataFrame(columns=required_c_cols)
        cameras_df.to_csv("cameras.csv", index=False)
    else:
        missing_c = [c for c in required_c_cols if c not in cameras_df.columns]
        if missing_c:
            for col in missing_c:
                cameras_df[col] = "N/A" # Default assignment
            cameras_df.to_csv("cameras.csv", index=False)
            st.warning("⚠️ cameras.csv schema auto-corrected.")

    return fields_df, cameras_df

def show_field_management():
    st.title("🌾 Field & Camera Management")
    st.write("Register agricultural fields, manage IoT deployments, and monitor spatial intelligence.")
    st.markdown("---")

    # Load & Validate Data
    f_df = load_fields()
    c_df = load_cameras()
    f_df, c_df = ensure_schemas(f_df, c_df)
    d_df = load_detection_logs()

    tab_reg, tab_mgmt, tab_map, tab_dash = st.tabs([
        "📝 Registration", 
        "⚙️ Management & Operations", 
        "🌍 IoT Deployment Map",
        "📊 Field Intelligence Dashboard"
    ])

    # --- TAB 1: REGISTRATION ---
    with tab_reg:
        col_reg1, col_reg2 = st.columns(2)
        with col_reg1:
            with st.expander("Register New Field", expanded=True):
                with st.form("new_field_form", clear_on_submit=True):
                    f_name = st.text_input("Field Name", placeholder="e.g., North Wheat Sector")
                    f_crop = st.text_input("Crop Type", placeholder="e.g., Corn, Wheat")
                    f_area = st.number_input("Area Size (Acres)", min_value=1.0, value=10.0)
                    f_lat = st.number_input("Latitude", value=41.8781, format="%.6f")
                    f_lon = st.number_input("Longitude", value=-87.6298, format="%.6f")
                    submitted = st.form_submit_button("Add Field")
                    
                    if submitted:
                        if f_name and f_crop:
                            f_id_num = len(f_df) + 1
                            if not f_df.empty:
                                try:
                                    last_id = f_df.iloc[-1]['field_id'].split('-')[-1]
                                    f_id_num = int(last_id) + 1
                                except: pass
                            new_f_id = f"FLD-{f_id_num:03d}"
                            
                            if add_field(new_f_id, f_name, f_crop, f_area, f_lat, f_lon):
                                st.success(f"Field {f_name} added successfully!")
                                st.rerun()
                        else:
                            st.error("Missing Field Name or Crop Type.")

        with col_reg2:
            with st.expander("Deploy IoT Camera", expanded=True):
                if f_df.empty:
                    st.warning("Register a Field before deploying a Camera.")
                else:
                    with st.form("new_camera_form", clear_on_submit=True):
                        c_name = st.text_input("Camera Name", placeholder="e.g., CAM-NORTHEAST-01")
                        field_dict = {row['field_name']: row['field_id'] for _, row in f_df.iterrows()}
                        sel_f_name = st.selectbox("Assign to Field", options=list(field_dict.keys()))
                        
                        f_match = f_df[f_df['field_name'] == sel_f_name].iloc[0]
                        c_lat = st.number_input("Camera Latitude", value=float(f_match['latitude']) + 0.0010, format="%.6f")
                        c_lon = st.number_input("Camera Longitude", value=float(f_match['longitude']) + 0.0010, format="%.6f")
                        submitted_c = st.form_submit_button("Add Camera")

                        if submitted_c:
                            if c_name:
                                # Auto ID Generation logic
                                next_c_num = 1
                                if not c_df.empty:
                                    try:
                                        # Extract digits, get max, add 1.
                                        nums = c_df['camera_id'].str.extract(r'(\d+)').astype(float)
                                        if not nums.isna().all().all():
                                            next_c_num = int(nums.max() + 1)
                                    except:
                                        next_c_num = len(c_df) + 1
                                new_c_id = f"CAM-{next_c_num:04d}"
                                
                                if add_camera(new_c_id, c_name, field_dict[sel_f_name], c_lat, c_lon, "Online"):
                                    st.success(f"Camera deployed as {new_c_id}!")
                                    st.rerun()
                            else:
                                st.error("Missing Camera Name.")

    # --- TAB 2: MANAGEMENT (CRUD) ---
    with tab_mgmt:
        st.subheader("Field Registry")
        if not f_df.empty:
            for i, row in f_df.iterrows():
                with st.expander(f"🌾 {row['field_name']} ({row['field_id']})"):
                    # Edit / Delete row
                    with st.form(f"edit_f_{row['field_id']}"):
                        e_c1, e_c2, e_c3 = st.columns(3)
                        n_name = e_c1.text_input("Field Name", value=row['field_name'])
                        n_crop = e_c2.text_input("Crop Type", value=row['crop_type'])
                        n_area = e_c3.number_input("Area Size", value=float(row['area_size']))
                        e_c4, e_c5 = st.columns(2)
                        n_lat = e_c4.number_input("Latitude", value=float(row['latitude']), format="%.6f")
                        n_lon = e_c5.number_input("Longitude", value=float(row['longitude']), format="%.6f")
                        
                        btn_c1, btn_c2 = st.columns([1, 5])
                        save_btn = btn_c1.form_submit_button("Save Changes")
                        del_btn = btn_c2.form_submit_button("🗑️ Delete Field", type="primary")

                        if save_btn:
                            if update_field(row['field_id'], n_name, n_crop, n_area, n_lat, n_lon):
                                st.success("Updated field.")
                                st.rerun()
                            else: st.error("Failed to update.")

                        if del_btn:
                            # Dependency Check
                            assigned_cams = c_df[c_df['field_id'] == row['field_id']]
                            if not assigned_cams.empty:
                                st.error(f"Cannot delete field because {len(assigned_cams)} camera(s) are still assigned to it.")
                            else:
                                if delete_field(row['field_id']):
                                    st.success("Field deleted.")
                                    st.rerun()
                                else: st.error("Failed to delete.")
        else:
            st.info("No fields registered.")

        st.markdown("---")
        st.subheader("IoT Camera Registry")
        if not c_df.empty:
            for i, row in c_df.iterrows():
                f_mapped = "Unknown"
                if not f_df.empty:
                    m_f = f_df[f_df['field_id'] == row['field_id']]
                    if not m_f.empty: f_mapped = m_f.iloc[0]['field_name']

                status_emoji = "🟢" if str(row['status']).lower() == "online" else "🔴"
                with st.expander(f"{status_emoji} {row['camera_name']} ({row['camera_id']}) - Assigned to: {f_mapped}"):
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        st.write(f"**Coordinates:** {row['latitude']}, {row['longitude']}")
                    with c2:
                        st.write(f"**Current Status:** {row['status']}")
                        
                        # Enable/Disable logic
                        if str(row['status']).lower() == "online":
                            if st.button("Disable Component", key=f"dis_{row['camera_id']}"):
                                if update_camera_status(row['camera_id'], "Offline"): st.rerun()
                        else:
                            if st.button("Enable Component", key=f"en_{row['camera_id']}"):
                                if update_camera_status(row['camera_id'], "Online"): st.rerun()
                    with c3:
                        if st.button("🗑️ Delete Camera", key=f"del_{row['camera_id']}", type="primary"):
                            if delete_camera(row['camera_id']):
                                st.success("Camera deleted.")
                                st.rerun()
        else:
            st.info("No cameras registered.")

    # --- TAB 3: IOT DEPLOYMENT MAP ---
    with tab_map:
        st.subheader("🌍 Spatial Intelligence Map")
        map_frames = []

        if not f_df.empty:
            f_map = f_df.copy()
            f_map["lat"] = f_map["latitude"].astype(float)
            f_map["lon"] = f_map["longitude"].astype(float)
            f_map["Color"] = "#00FF00"  # Green
            f_map["Camera Name"] = f_map["field_name"]
            f_map["Assigned Field"] = "Field Zone"
            f_map["Last Detection"] = "N/A"
            map_frames.append(f_map[["lat", "lon", "Color", "Camera Name", "Assigned Field", "Last Detection"]])

        if not c_df.empty:
            c_map = c_df.copy()
            c_map["lat"] = c_map["latitude"].astype(float)
            c_map["lon"] = c_map["longitude"].astype(float)
            c_map["Color"] = "#FF0000"  # Red
            
            last_dets = []
            assigned_fields = []
            for _, row in c_map.iterrows():
                c_id = row['camera_id']
                f_id = row['field_id']
                
                f_match = f_df[f_df['field_id'] == f_id] if not f_df.empty else pd.DataFrame()
                assigned_fields.append(f_match.iloc[0]['field_name'] if not f_match.empty else "Unknown Field")
                
                if not d_df.empty and 'camera_id' in d_df.columns:
                    c_dets = d_df[d_df['camera_id'] == c_id]
                    if not c_dets.empty:
                        last_dets.append(c_dets.sort_values(by="timestamp", ascending=False).iloc[0]['timestamp'])
                    else:
                        last_dets.append("Never")
                else:
                    last_dets.append("Never")
                    
            c_map["Last Detection"] = last_dets
            c_map["Assigned Field"] = assigned_fields
            c_map["Camera Name"] = c_map["camera_name"]
            
            map_frames.append(c_map[["lat", "lon", "Color", "Camera Name", "Assigned Field", "Last Detection"]])

        if map_frames:
            combined_df = pd.concat(map_frames, ignore_index=True)
            try:
                st.map(combined_df, latitude="lat", longitude="lon", color="Color", zoom=12)
            except Exception:
                st.map(combined_df, zoom=12)
        else:
            st.info("No geospatial data to map. Please register fields and cameras.")

    # --- TAB 4: DASHBOARD & SUMMARIES ---
    with tab_dash:
        dash_c1, dash_c2 = st.columns(2)
        
        with dash_c1:
            st.subheader("📋 Field Event Summary")
            if not f_df.empty:
                sum_data = []
                for _, f_row in f_df.iterrows():
                    f_id = f_row['field_id']
                    f_name = f_row['field_name']
                    
                    num_cams = len(c_df[c_df['field_id'] == f_id]) if not c_df.empty else 0
                    tot_int = 0
                    hi_risk = 0
                    last_det = "None"
                    
                    if not d_df.empty:
                        f_dets = d_df[(d_df.get('field_id') == f_id) | (d_df.get('field_name') == f_name)]
                        if not f_dets.empty:
                            tot_int = len(f_dets)
                            hi_risk = len(f_dets[f_dets.get('threat_level') == 'High'])
                            f_dets_sort = f_dets.sort_values(by="timestamp", ascending=False)
                            last_det = f_dets_sort.iloc[0]['timestamp']
                            
                    sum_data.append({
                        "Field": f_name,
                        "Total Intrusions": tot_int,
                        "High Risk Events": hi_risk,
                        "Last Detection Time": last_det,
                        "Number of Cameras": num_cams
                    })
                st.dataframe(pd.DataFrame(sum_data), hide_index=True, use_container_width=True)
            else:
                st.info("No Field Data.")

        with dash_c2:
            st.subheader("📡 Camera Status Panel")
            if not c_df.empty:
                cam_data = []
                for _, c_row in c_df.iterrows():
                    c_id = c_row['camera_id']
                    c_name = c_row['camera_name']
                    status = c_row['status']
                    
                    last_det = "Never"
                    if not d_df.empty and 'camera_id' in d_df.columns:
                        c_dets = d_df[d_df['camera_id'] == c_id]
                        if not c_dets.empty:
                            last_det = c_dets.sort_values(by="timestamp", ascending=False).iloc[0]['timestamp']

                    cam_data.append({
                        "Camera Name": c_name,
                        "Status": "🟢 Online" if status.lower() == "online" else f"🔴 {status}",
                        "Last Detection": last_det,
                        "Camera ID": c_id
                    })
                st.dataframe(pd.DataFrame(cam_data), hide_index=True, use_container_width=True)
            else:
                st.info("No Camera Data.")

if __name__ == "__main__":
    show_field_management()
