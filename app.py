"""
AI Drone Vision System - Main Flask Application
Real-time drone surveillance dashboard with YOLOv8 object detection.
"""

import cv2
import time
import random
import os
from datetime import datetime
from flask import Flask, render_template, Response, jsonify, request
from threading import Thread, Lock
from detector import DroneDetector

app = Flask(__name__)

# Global state
detector = DroneDetector(model_size='yolov8n.pt', confidence_threshold=0.4)
camera = None
camera_lock = Lock()
camera_active = False

# Simulated drone telemetry
telemetry = {
    'battery': 100,
    'altitude': 150,
    'speed': 0,
    'latitude': 37.7749,
    'longitude': -122.4194,
    'heading': 0,
    'status': 'STANDBY',
    'signal_strength': 95,
    'temperature': 28
}
telemetry_lock = Lock()


def update_telemetry():
    """Simulate drone telemetry updates."""
    global telemetry
    while True:
        with telemetry_lock:
            # Simulate battery drain when camera is active
            if camera_active and telemetry['battery'] > 5:
                telemetry['battery'] = max(5, telemetry['battery'] - 0.02)
            
            # Simulate GPS drift
            telemetry['latitude'] += random.uniform(-0.0001, 0.0001)
            telemetry['longitude'] += random.uniform(-0.0001, 0.0001)
            
            # Simulate heading changes
            telemetry['heading'] = (telemetry['heading'] + random.uniform(-2, 2)) % 360
            
            # Simulate altitude fluctuation
            telemetry['altitude'] += random.uniform(-1, 1)
            telemetry['altitude'] = max(50, min(300, telemetry['altitude']))
            
            # Simulate speed when active
            if camera_active:
                telemetry['speed'] = random.uniform(5, 25)
                telemetry['status'] = 'SURVEILLANCE'
            else:
                telemetry['speed'] = 0
                telemetry['status'] = 'STANDBY'
            
            # Simulate signal strength
            telemetry['signal_strength'] = min(100, max(60, telemetry['signal_strength'] + random.uniform(-2, 2)))
            
            # Simulate temperature
            telemetry['temperature'] = 28 + random.uniform(-2, 2)
        
        time.sleep(0.5)


# Start telemetry thread
telemetry_thread = Thread(target=update_telemetry, daemon=True)
telemetry_thread.start()


def get_camera():
    """Get or create camera instance."""
    global camera
    with camera_lock:
        if camera is None:
            camera = cv2.VideoCapture(0)
            camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            camera.set(cv2.CAP_PROP_FPS, 30)
            camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return camera


def release_camera():
    """Release camera resources."""
    global camera
    with camera_lock:
        if camera is not None:
            camera.release()
            camera = None


def generate_frames():
    """Generate video frames with detection overlays."""
    global camera_active
    
    cam = get_camera()
    frame_skip = 0
    
    while camera_active:
        success, frame = cam.read()
        if not success:
            continue
        
        # Apply detection
        frame = detector.detect(frame, skip_frames=frame_skip)
        
        # Add HUD overlay
        frame = add_hud_overlay(frame)
        
        # Encode frame as JPEG
        encode_params = [cv2.IMWRITE_JPEG_QUALITY, 80]
        _, buffer = cv2.imencode('.jpg', frame, encode_params)
        frame_bytes = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')


def add_hud_overlay(frame: cv2.Mat) -> cv2.Mat:
    """Add heads-up display overlay to frame."""
    height, width = frame.shape[:2]
    
    # Semi-transparent overlay areas
    overlay = frame.copy()
    
    # Top-left: System status
    cv2.rectangle(overlay, (10, 10), (200, 80), (0, 0, 0), -1)
    frame = cv2.addWeighted(overlay, 0.6, frame, 0.4, 0)
    
    with telemetry_lock:
        # Draw status text
        cv2.putText(frame, f"FPS: {detector.get_stats()['fps']}", (20, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 100), 1, cv2.LINE_AA)
        cv2.putText(frame, f"ALT: {telemetry['altitude']:.0f}m", (20, 55),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 100), 1, cv2.LINE_AA)
        cv2.putText(frame, f"SPD: {telemetry['speed']:.1f} m/s", (20, 75),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 100), 1, cv2.LINE_AA)
    
    # Crosshair in center
    center_x, center_y = width // 2, height // 2
    crosshair_size = 30
    cv2.line(frame, (center_x - crosshair_size, center_y), (center_x - 10, center_y), (0, 255, 100), 1)
    cv2.line(frame, (center_x + 10, center_y), (center_x + crosshair_size, center_y), (0, 255, 100), 1)
    cv2.line(frame, (center_x, center_y - crosshair_size), (center_x, center_y - 10), (0, 255, 100), 1)
    cv2.line(frame, (center_x, center_y + 10), (center_x, center_y + crosshair_size), (0, 255, 100), 1)
    
    # Corner brackets
    bracket_size = 50
    bracket_thickness = 2
    color = (0, 255, 100)
    
    # Top-left bracket
    cv2.line(frame, (10, 90), (10 + bracket_size, 90), color, bracket_thickness)
    cv2.line(frame, (10, 90), (10, 90 + bracket_size), color, bracket_thickness)
    
    # Top-right bracket
    cv2.line(frame, (width - 10, 90), (width - 10 - bracket_size, 90), color, bracket_thickness)
    cv2.line(frame, (width - 10, 90), (width - 10, 90 + bracket_size), color, bracket_thickness)
    
    # Bottom-left bracket
    cv2.line(frame, (10, height - 10), (10 + bracket_size, height - 10), color, bracket_thickness)
    cv2.line(frame, (10, height - 10), (10, height - 10 - bracket_size), color, bracket_thickness)
    
    # Bottom-right bracket
    cv2.line(frame, (width - 10, height - 10), (width - 10 - bracket_size, height - 10), color, bracket_thickness)
    cv2.line(frame, (width - 10, height - 10), (width - 10, height - 10 - bracket_size), color, bracket_thickness)
    
    # Timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cv2.putText(frame, timestamp, (width - 200, height - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 100), 1, cv2.LINE_AA)
    
    # Recording indicator
    cv2.circle(frame, (width - 220, height - 25), 5, (0, 0, 255), -1)
    cv2.putText(frame, "REC", (width - 210, height - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1, cv2.LINE_AA)
    
    return frame


@app.route('/')
def index():
    """Render the main dashboard."""
    return render_template('index.html')


@app.route('/video_feed')
def video_feed():
    """Video streaming route."""
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/api/start_camera', methods=['POST'])
def start_camera():
    """Start the camera feed."""
    global camera_active
    camera_active = True
    get_camera()
    return jsonify({'status': 'success', 'message': 'Camera started'})


@app.route('/api/stop_camera', methods=['POST'])
def stop_camera():
    """Stop the camera feed."""
    global camera_active
    camera_active = False
    time.sleep(0.5)  # Allow time for stream to stop
    release_camera()
    return jsonify({'status': 'success', 'message': 'Camera stopped'})


@app.route('/api/snapshot', methods=['POST'])
def take_snapshot():
    """Capture a snapshot from the current feed."""
    if not camera_active:
        return jsonify({'status': 'error', 'message': 'Camera not active'}), 400
    
    cam = get_camera()
    success, frame = cam.read()
    
    if not success:
        return jsonify({'status': 'error', 'message': 'Failed to capture frame'}), 500
    
    # Apply detection to snapshot
    frame = detector.detect(frame)
    frame = add_hud_overlay(frame)
    
    # Save snapshot
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"snapshots/snapshot_{timestamp}.jpg"
    cv2.imwrite(filename, frame)
    
    return jsonify({
        'status': 'success',
        'message': 'Snapshot saved',
        'filename': filename
    })


@app.route('/api/telemetry')
def get_telemetry():
    """Get current drone telemetry data."""
    with telemetry_lock:
        stats = detector.get_stats()
        return jsonify({
            **telemetry,
            'fps': stats['fps'],
            'active_detections': stats['detections'],
            'object_counts': stats['object_counts'],
            'camera_active': camera_active
        })


@app.route('/api/detections')
def get_detections():
    """Get recent detection history."""
    return jsonify(detector.get_recent_detections())


@app.route('/api/reset_battery', methods=['POST'])
def reset_battery():
    """Reset battery level (for demo purposes)."""
    global telemetry
    with telemetry_lock:
        telemetry['battery'] = 100
    return jsonify({'status': 'success', 'message': 'Battery reset'})


if __name__ == '__main__':
    # Ensure snapshots directory exists
    os.makedirs('snapshots', exist_ok=True)
    
    print("\n" + "=" * 50)
    print("🚁 AI DRONE VISION SYSTEM")
    print("=" * 50)
    print("Starting surveillance dashboard...")
    print("Access at: [127.0.0.1](http://127.0.0.1:5000)")
    print("=" * 50 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
