"""
Helmet Detection System using YOLOv8 Nano
Real-time safety monitoring for industrial environments

Author: Safety AI System
Date: 2026-01-30
"""

import cv2
import numpy as np
from ultralytics import YOLO
import sqlite3
from datetime import datetime
import os
import json
from typing import Tuple, List, Dict, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BlurDetector:
    """Detects blurry frames using Laplacian variance"""
    
    def __init__(self, threshold: float = 100.0):
        self.threshold = threshold
    
    def is_blurry(self, image: np.ndarray) -> bool:
        """
        Detect if image is blurry using Laplacian variance
        
        Args:
            image: Input image as numpy array
            
        Returns:
            True if image is blurry, False otherwise
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        variance = cv2.Laplacian(gray, cv2.CV_64F).var()
        return variance < self.threshold

class ViolationLogger:
    """Handles violation logging to SQLite database"""
    
    def __init__(self, db_path: str = "safety_violations.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database with violations table"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS violations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    camera_id TEXT,
                    violation_type TEXT NOT NULL,
                    confidence REAL,
                    person_count INTEGER,
                    helmet_count INTEGER,
                    image_path TEXT,
                    details TEXT
                )
            """)
            conn.commit()
    
    def log_violation(self, violation_data: Dict):
        """Log a safety violation to database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO violations 
                (timestamp, camera_id, violation_type, confidence, person_count, helmet_count, image_path, details)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                violation_data['timestamp'],
                violation_data.get('camera_id', 'Unknown'),
                violation_data['violation_type'],
                violation_data.get('confidence', 0.0),
                violation_data.get('person_count', 0),
                violation_data.get('helmet_count', 0),
                violation_data.get('image_path', ''),
                json.dumps(violation_data.get('details', {}))
            ))
            conn.commit()
    
    def get_violations(self, limit: int = 100) -> List[Dict]:
        """Retrieve recent violations from database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM violations 
                ORDER BY timestamp DESC 
                LIMIT ?
            """, (limit,))
            
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

class HelmetDetector:
    """Main helmet detection system using YOLOv8 Nano"""
    
    def __init__(self, 
                 model_path: str = "yolov8n.pt",
                 confidence_threshold: float = 0.6,
                 blur_threshold: float = 100.0):
        """
        Initialize helmet detector
        
        Args:
            model_path: Path to YOLOv8 model
            confidence_threshold: Minimum confidence for detections
            blur_threshold: Threshold for blur detection
        """
        self.model = YOLO(model_path)
        self.confidence_threshold = confidence_threshold
        self.blur_detector = BlurDetector(blur_threshold)
        self.violation_logger = ViolationLogger()
        
        # Class mappings from the dataset
        self.class_mapping = {
            'Fall-Detected': 0,
            'Gloves': 1,
            'Goggles': 2,
            'Hardhat': 3,
            'Ladder': 4,
            'Mask': 5,
            'NO-Gloves': 6,
            'NO-Goggles': 7,
            'NO-Hardhat': 8,
            'NO-Mask': 9,
            'NO-Safety Vest': 10,
            'Person': 11,
            'Safety Cone': 12,
            'Safety Vest': 13
        }
        
        # Reverse mapping
        self.id_to_class = {v: k for k, v in self.class_mapping.items()}
        
        # Classes we care about for helmet detection
        self.person_class_id = 11
        self.hardhat_class_id = 3
        self.no_hardhat_class_id = 8
        
    def preprocess_frame(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """
        Preprocess frame for detection
        
        Args:
            frame: Input frame
            
        Returns:
            Preprocessed frame or None if frame is blurry
        """
        if self.blur_detector.is_blurry(frame):
            logger.warning("Frame rejected due to blur")
            return None
        
        return frame
    
    def detect_objects(self, frame: np.ndarray) -> Dict:
        """
        Perform object detection on frame
        
        Args:
            frame: Input frame
            
        Returns:
            Detection results dictionary
        """
        results = self.model(frame, conf=self.confidence_threshold)
        
        detections = {
            'persons': [],
            'hardhats': [],
            'no_hardhats': [],
            'all_detections': []
        }
        
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    class_id = int(box.cls)
                    confidence = float(box.conf)
                    bbox = box.xyxy[0].tolist()  # [x1, y1, x2, y2]
                    
                    detection = {
                        'class_id': class_id,
                        'class_name': self.id_to_class.get(class_id, 'Unknown'),
                        'confidence': confidence,
                        'bbox': bbox
                    }
                    
                    detections['all_detections'].append(detection)
                    
                    if class_id == self.person_class_id:
                        detections['persons'].append(detection)
                    elif class_id == self.hardhat_class_id:
                        detections['hardhats'].append(detection)
                    elif class_id == self.no_hardhat_class_id:
                        detections['no_hardhats'].append(detection)
        
        return detections
    
    def calculate_overlap(self, box1: List[float], box2: List[float]) -> float:
        """
        Calculate overlap ratio between two bounding boxes
        
        Args:
            box1: First bounding box [x1, y1, x2, y2]
            box2: Second bounding box [x1, y1, x2, y2]
            
        Returns:
            Overlap ratio (0-1)
        """
        x1 = max(box1[0], box2[0])
        y1 = max(box1[1], box2[1])
        x2 = min(box1[2], box2[2])
        y2 = min(box1[3], box2[3])
        
        if x2 <= x1 or y2 <= y1:
            return 0.0
        
        intersection = (x2 - x1) * (y2 - y1)
        area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
        area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0.0
    
    def check_helmet_compliance(self, detections: Dict) -> Dict:
        """
        Check helmet compliance using violation rule engine
        
        Args:
            detections: Detection results
            
        Returns:
            Compliance analysis results
        """
        persons = detections['persons']
        hardhats = detections['hardhats']
        
        violations = []
        compliant_persons = []
        
        for person in persons:
            person_bbox = person['bbox']
            has_helmet = False
            
            # Check if any helmet overlaps with this person
            for helmet in hardhats:
                helmet_bbox = helmet['bbox']
                overlap = self.calculate_overlap(person_bbox, helmet_bbox)
                
                # If helmet overlaps significantly with person, consider compliant
                if overlap > 0.1:  # 10% overlap threshold
                    has_helmet = True
                    break
            
            if has_helmet:
                compliant_persons.append(person)
            else:
                violations.append({
                    'person': person,
                    'violation_type': 'NO_HELMET',
                    'severity': 'HIGH',
                    'message': f"Person detected without safety helmet (confidence: {person['confidence']:.2f})"
                })
        
        return {
            'total_persons': len(persons),
            'total_helmets': len(hardhats),
            'compliant_persons': len(compliant_persons),
            'violations': violations,
            'compliance_rate': len(compliant_persons) / len(persons) if persons else 1.0
        }
    
    def annotate_frame(self, frame: np.ndarray, detections: Dict, compliance: Dict) -> np.ndarray:
        """
        Annotate frame with detection results and violations
        
        Args:
            frame: Input frame
            detections: Detection results
            compliance: Compliance analysis
            
        Returns:
            Annotated frame
        """
        annotated_frame = frame.copy()
        
        # Draw persons
        for person in detections['persons']:
            bbox = person['bbox']
            x1, y1, x2, y2 = map(int, bbox)
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(annotated_frame, f"Person {person['confidence']:.2f}", 
                       (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        # Draw helmets
        for helmet in detections['hardhats']:
            bbox = helmet['bbox']
            x1, y1, x2, y2 = map(int, bbox)
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
            cv2.putText(annotated_frame, f"Helmet {helmet['confidence']:.2f}", 
                       (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
        
        # Highlight violations
        for violation in compliance['violations']:
            person = violation['person']
            bbox = person['bbox']
            x1, y1, x2, y2 = map(int, bbox)
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 0, 255), 3)
            cv2.putText(annotated_frame, "VIOLATION!", 
                       (x1, y1-30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Add status text
        status_text = f"Persons: {compliance['total_persons']} | Helmets: {compliance['total_helmets']} | Violations: {len(compliance['violations'])}"
        cv2.putText(annotated_frame, status_text, (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # Add compliance rate
        compliance_color = (0, 255, 0) if compliance['compliance_rate'] >= 0.9 else (0, 165, 255) if compliance['compliance_rate'] >= 0.7 else (0, 0, 255)
        compliance_text = f"Compliance: {compliance['compliance_rate']:.1%}"
        cv2.putText(annotated_frame, compliance_text, (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, compliance_color, 2)
        
        return annotated_frame
    
    def save_violation_frame(self, frame: np.ndarray, timestamp: str) -> str:
        """Save frame with violation for evidence"""
        violations_dir = "violation_screenshots"
        os.makedirs(violations_dir, exist_ok=True)
        
        filename = f"violation_{timestamp.replace(':', '-').replace(' ', '_')}.jpg"
        filepath = os.path.join(violations_dir, filename)
        cv2.imwrite(filepath, frame)
        return filepath
    
    def process_frame(self, frame: np.ndarray, camera_id: str = "default") -> Dict:
        """
        Process a single frame for helmet detection
        
        Args:
            frame: Input frame
            camera_id: Camera identifier
            
        Returns:
            Processing results
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Preprocess frame
        processed_frame = self.preprocess_frame(frame)
        if processed_frame is None:
            return {
                'status': 'rejected',
                'reason': 'blurry_frame',
                'timestamp': timestamp
            }
        
        # Detect objects
        detections = self.detect_objects(processed_frame)
        
        # Check compliance
        compliance = self.check_helmet_compliance(detections)
        
        # Log violations if any
        if compliance['violations']:
            violation_frame_path = self.save_violation_frame(frame, timestamp)
            
            for violation in compliance['violations']:
                violation_data = {
                    'timestamp': timestamp,
                    'camera_id': camera_id,
                    'violation_type': violation['violation_type'],
                    'confidence': violation['person']['confidence'],
                    'person_count': compliance['total_persons'],
                    'helmet_count': compliance['total_helmets'],
                    'image_path': violation_frame_path,
                    'details': {
                        'severity': violation['severity'],
                        'message': violation['message'],
                        'compliance_rate': compliance['compliance_rate']
                    }
                }
                self.violation_logger.log_violation(violation_data)
                logger.warning(f"Safety violation detected: {violation['message']}")
        
        return {
            'status': 'processed',
            'timestamp': timestamp,
            'detections': detections,
            'compliance': compliance,
            'annotated_frame': self.annotate_frame(frame, detections, compliance)
        }

if __name__ == "__main__":
    # Example usage
    detector = HelmetDetector()
    
    # Test with webcam
    cap = cv2.VideoCapture(0)
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        result = detector.process_frame(frame)
        
        if result['status'] == 'processed':
            cv2.imshow('Helmet Detection', result['annotated_frame'])
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()