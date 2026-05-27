"""
YOLOv8 Object Detection Module
Handles all computer vision operations for the drone surveillance system.
"""

import cv2
import numpy as np
from ultralytics import YOLO
from collections import deque
from threading import Lock
import time


class DroneDetector:
    """
    Real-time object detector using YOLOv8.
    Optimized for low-latency streaming with frame skipping and threading support.
    """

    # Define color schemes for different object categories
    COLORS = {
        'person': (0, 255, 100),      # Neon green for humans
        'vehicle': (255, 100, 0),      # Orange for vehicles
        'animal': (255, 255, 0),       # Yellow for animals
        'default': (0, 200, 255)       # Cyan for other objects
    }

    # Object category mappings (COCO dataset classes)
    VEHICLE_CLASSES = {'car', 'motorcycle', 'airplane', 'bus', 'train', 'truck', 'boat', 'bicycle'}
    ANIMAL_CLASSES = {'bird', 'cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe'}

    def __init__(self, model_size: str = 'yolov8n.pt', confidence_threshold: float = 0.5):
        """
        Initialize the detector with specified model and confidence threshold.
        
        Args:
            model_size: YOLOv8 model variant (n/s/m/l/x)
            confidence_threshold: Minimum confidence for detections
        """
        self.model = YOLO(model_size)
        self.confidence_threshold = confidence_threshold
        self.lock = Lock()
        
        # Detection history for analytics
        self.detection_history = deque(maxlen=100)
        
        # Performance metrics
        self.fps = 0
        self.frame_count = 0
        self.start_time = time.time()
        
        # Current detections storage
        self.current_detections = []
        self.object_counts = {}

    def get_color(self, class_name: str) -> tuple:
        """Get the appropriate color for an object class."""
        if class_name == 'person':
            return self.COLORS['person']
        elif class_name in self.VEHICLE_CLASSES:
            return self.COLORS['vehicle']
        elif class_name in self.ANIMAL_CLASSES:
            return self.COLORS['animal']
        return self.COLORS['default']

    def detect(self, frame: np.ndarray, skip_frames: int = 0) -> np.ndarray:
        """
        Run object detection on a frame.
        
        Args:
            frame: Input BGR image
            skip_frames: Number of frames to skip for performance
            
        Returns:
            Annotated frame with detection boxes
        """
        self.frame_count += 1
        
        # Calculate FPS
        elapsed = time.time() - self.start_time
        if elapsed > 0:
            self.fps = self.frame_count / elapsed
        
        # Reset counters periodically
        if self.frame_count > 1000:
            self.frame_count = 0
            self.start_time = time.time()

        # Run YOLO inference
        results = self.model(frame, verbose=False, conf=self.confidence_threshold)
        
        with self.lock:
            self.current_detections = []
            self.object_counts = {}
        
        # Process detections
        for result in results:
            boxes = result.boxes
            if boxes is None:
                continue
                
            for box in boxes:
                # Extract detection data
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                confidence = float(box.conf[0])
                class_id = int(box.cls[0])
                class_name = self.model.names[class_id]
                
                # Get color based on object type
                color = self.get_color(class_name)
                
                # Draw bounding box with glow effect
                self._draw_detection_box(frame, x1, y1, x2, y2, class_name, confidence, color)
                
                # Update counts and history
                with self.lock:
                    self.current_detections.append({
                        'class': class_name,
                        'confidence': confidence,
                        'bbox': [x1, y1, x2, y2],
                        'timestamp': time.time()
                    })
                    self.object_counts[class_name] = self.object_counts.get(class_name, 0) + 1
        
        # Add detection to history
        if self.current_detections:
            self.detection_history.append({
                'timestamp': time.time(),
                'count': len(self.current_detections),
                'objects': list(self.object_counts.keys())
            })
        
        return frame

    def _draw_detection_box(self, frame: np.ndarray, x1: int, y1: int, x2: int, y2: int,
                            class_name: str, confidence: float, color: tuple):
        """Draw a stylized detection box with label."""
        # Outer glow effect
        cv2.rectangle(frame, (x1 - 2, y1 - 2), (x2 + 2, y2 + 2), color, 1)
        
        # Main bounding box
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        
        # Corner accents for cyberpunk style
        corner_length = min(20, (x2 - x1) // 4, (y2 - y1) // 4)
        
        # Top-left corner
        cv2.line(frame, (x1, y1), (x1 + corner_length, y1), color, 3)
        cv2.line(frame, (x1, y1), (x1, y1 + corner_length), color, 3)
        
        # Top-right corner
        cv2.line(frame, (x2, y1), (x2 - corner_length, y1), color, 3)
        cv2.line(frame, (x2, y1), (x2, y1 + corner_length), color, 3)
        
        # Bottom-left corner
        cv2.line(frame, (x1, y2), (x1 + corner_length, y2), color, 3)
        cv2.line(frame, (x1, y2), (x1, y2 - corner_length), color, 3)
        
        # Bottom-right corner
        cv2.line(frame, (x2, y2), (x2 - corner_length, y2), color, 3)
        cv2.line(frame, (x2, y2), (x2, y2 - corner_length), color, 3)
        
        # Label background
        label = f"{class_name.upper()} {confidence:.0%}"
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.5
        thickness = 1
        (text_width, text_height), baseline = cv2.getTextSize(label, font, font_scale, thickness)
        
        # Draw label background
        cv2.rectangle(frame, (x1, y1 - text_height - 10), (x1 + text_width + 10, y1), (0, 0, 0), -1)
        cv2.rectangle(frame, (x1, y1 - text_height - 10), (x1 + text_width + 10, y1), color, 1)
        
        # Draw label text
        cv2.putText(frame, label, (x1 + 5, y1 - 5), font, font_scale, color, thickness, cv2.LINE_AA)

    def get_stats(self) -> dict:
        """Get current detection statistics."""
        with self.lock:
            return {
                'fps': round(self.fps, 1),
                'detections': len(self.current_detections),
                'object_counts': dict(self.object_counts),
                'history_count': len(self.detection_history)
            }

    def get_recent_detections(self, limit: int = 10) -> list:
        """Get recent detection history."""
        with self.lock:
            return list(self.detection_history)[-limit:]
