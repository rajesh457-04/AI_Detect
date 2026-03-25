import cv2
from utils.threat_mapping import get_threat_level

def process_frame(model, frame, base_conf=0.60, tracking=True, frame_id=0):
    """
    Single canonical detection function used by ALL sources.
    Eliminates the duplicate 60-line loop in live_monitoring.py
    Returns: (annotated_frame, valid_detections, all_boxes_info)
    """
    try:
        if tracking:
            results = model.track(frame, conf=0.15, persist=True)
        else:
            results = model(frame, conf=0.15)
    except Exception:
        results = model(frame, conf=0.15)

    annotated = frame.copy()
    valid_detections = []
    all_boxes = []
    
    if results[0].boxes is None:
        return annotated, valid_detections, all_boxes

    for box in results[0].boxes:
        cls_id = int(box.cls[0])
        if cls_id >= len(model.names):
            continue
        name = model.names[cls_id]
        conf = float(box.conf[0])
        threat = get_threat_level(name)
        track_id = int(box.id[0]) if box.id is not None else None
        
        # Threat-adjusted confidence threshold
        adj = base_conf + (0.0 if threat=="High" else 0.05 if threat=="Medium" else 0.10)
        valid = conf >= adj
        
        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
        cx, cy = (x1+x2)//2, (y1+y2)//2
        
        if valid:
            color = (0,0,255) if threat=="High" else (0,165,255) if threat=="Medium" else (0,255,0)
            thick = 3
        else:
            color = (192,192,192)
            thick = 1
        
        label = f"{name} {conf:.2f}"
        if track_id is not None:
            label += f" ID:{track_id}"
            
        cv2.rectangle(annotated, (x1,y1), (x2,y2), color, thick)
        cv2.putText(annotated, label, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)
        
        det = {"name": name, "conf": conf, "threat": threat,
               "track_id": track_id, "cx": cx, "cy": cy,
               "bbox": (x1,y1,x2,y2), "valid": valid}
        all_boxes.append(det)
        if valid:
            valid_detections.append(det)
    
    return annotated, valid_detections, all_boxes
