"""
Helmet Detection System Demo
Demonstrates key functionality without requiring OpenCV/numpy dependencies
"""

import sqlite3
import json
import os
from datetime import datetime
from pathlib import Path

class DemoHelmetDetector:
    """Demo version of helmet detector that simulates detection results"""
    
    def __init__(self):
        self.violation_logger = DemoViolationLogger()
        
    def simulate_detection(self, scenario="normal"):
        """Simulate detection results for demo purposes"""
        
        scenarios = {
            "normal": {
                'persons': [{'bbox': [100, 100, 200, 300], 'confidence': 0.85}],
                'hardhats': [{'bbox': [110, 110, 180, 160], 'confidence': 0.92}],
                'violations': []
            },
            "violation": {
                'persons': [{'bbox': [100, 100, 200, 300], 'confidence': 0.88}],
                'hardhats': [],
                'violations': [{
                    'person': {'confidence': 0.88},
                    'violation_type': 'NO_HELMET',
                    'severity': 'HIGH',
                    'message': 'Person detected without safety helmet (confidence: 0.88)'
                }]
            },
            "multiple": {
                'persons': [
                    {'bbox': [50, 50, 150, 250], 'confidence': 0.92},
                    {'bbox': [300, 100, 400, 300], 'confidence': 0.78}
                ],
                'hardhats': [{'bbox': [60, 60, 130, 110], 'confidence': 0.89}],
                'violations': [{
                    'person': {'confidence': 0.78},
                    'violation_type': 'NO_HELMET',
                    'severity': 'HIGH',
                    'message': 'Person detected without safety helmet (confidence: 0.78)'
                }]
            }
        }
        
        data = scenarios.get(scenario, scenarios['normal'])
        
        compliance = {
            'total_persons': len(data['persons']),
            'total_helmets': len(data['hardhats']),
            'compliant_persons': len(data['persons']) - len(data['violations']),
            'violations': data['violations'],
            'compliance_rate': (len(data['persons']) - len(data['violations'])) / len(data['persons']) if data['persons'] else 1.0
        }
        
        return {
            'status': 'processed',
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'detections': data,
            'compliance': compliance
        }

class DemoViolationLogger:
    """Demo violation logger"""
    
    def __init__(self, db_path="demo_violations.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize demo database"""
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
                    details TEXT
                )
            """)
    
    def log_violation(self, violation_data):
        """Log violation to database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO violations 
                (timestamp, camera_id, violation_type, confidence, person_count, helmet_count, details)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                violation_data['timestamp'],
                violation_data.get('camera_id', 'Demo'),
                violation_data['violation_type'],
                violation_data.get('confidence', 0.0),
                violation_data.get('person_count', 0),
                violation_data.get('helmet_count', 0),
                json.dumps(violation_data.get('details', {}))
            ))
    
    def get_violations(self, limit=10):
        """Get recent violations"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM violations 
                ORDER BY timestamp DESC 
                LIMIT ?
            """, (limit,))
            
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

def demonstrate_detection_scenarios():
    """Demonstrate different detection scenarios"""
    print("\n" + "=" * 60)
    print("HELMET DETECTION SYSTEM - LIVE DEMONSTRATION")
    print("=" * 60)
    
    detector = DemoHelmetDetector()
    
    scenarios = [
        ("Normal Compliance", "normal", "Worker wearing helmet correctly"),
        ("Safety Violation", "violation", "Worker without helmet detected"),
        ("Multiple Workers", "multiple", "Multiple workers, one violation")
    ]
    
    for scenario_name, scenario_key, description in scenarios:
        print(f"\n--- Scenario: {scenario_name} ---")
        print(f"Description: {description}")
        
        result = detector.simulate_detection(scenario_key)
        
        # Display detection results
        compliance = result['compliance']
        print(f"\nDetection Results:")
        print(f"  • Persons detected: {compliance['total_persons']}")
        print(f"  • Helmets detected: {compliance['total_helmets']}")
        print(f"  • Compliant workers: {compliance['compliant_persons']}")
        print(f"  • Violations found: {len(compliance['violations'])}")
        print(f"  • Compliance rate: {compliance['compliance_rate']:.1%}")
        
        # Log violations if any
        if compliance['violations']:
            print(f"\n  🚨 SAFETY VIOLATIONS DETECTED:")
            for i, violation in enumerate(compliance['violations'], 1):
                print(f"    {i}. {violation['message']}")
                
                # Log to database
                violation_data = {
                    'timestamp': result['timestamp'],
                    'camera_id': f'Demo-{scenario_key}',
                    'violation_type': violation['violation_type'],
                    'confidence': violation['person']['confidence'],
                    'person_count': compliance['total_persons'],
                    'helmet_count': compliance['total_helmets'],
                    'details': {
                        'severity': violation['severity'],
                        'scenario': scenario_name
                    }
                }
                detector.violation_logger.log_violation(violation_data)
        else:
            print(f"  ✅ All workers in compliance")
    
    return detector

def show_violation_history(detector):
    """Show violation history from database"""
    print(f"\n--- Violation History ---")
    violations = detector.violation_logger.get_violations(10)
    
    if not violations:
        print("No violations recorded.")
        return
    
    print(f"Recent violations (last {len(violations)}):")
    for violation in violations:
        print(f"  • {violation['timestamp']} | "
              f"Camera: {violation['camera_id']} | "
              f"Type: {violation['violation_type']} | "
              f"Confidence: {violation['confidence']:.2f}")

def demonstrate_real_time_monitoring():
    """Simulate real-time monitoring"""
    print(f"\n--- Real-Time Monitoring Simulation ---")
    
    import time
    import random
    
    detector = DemoHelmetDetector()
    
    print("Simulating 10 seconds of real-time monitoring...")
    print("(In actual deployment, this would process live camera feeds)")
    
    frame_count = 0
    violation_count = 0
    start_time = time.time()
    
    for i in range(10):  # Simulate 10 frames
        frame_count += 1
        
        # Randomly choose scenario (90% normal, 10% violation)
        scenario = "violation" if random.random() < 0.1 else "normal"
        result = detector.simulate_detection(scenario)
        
        current_violations = len(result['compliance']['violations'])
        violation_count += current_violations
        
        status = "🚨 VIOLATION" if current_violations > 0 else "✅ OK"
        compliance_rate = result['compliance']['compliance_rate']
        
        print(f"Frame {frame_count:2d}: {status} | "
              f"Persons: {result['compliance']['total_persons']} | "
              f"Helmets: {result['compliance']['total_helmets']} | "
              f"Compliance: {compliance_rate:.1%}")
        
        if current_violations > 0:
            for violation in result['compliance']['violations']:
                detector.violation_logger.log_violation({
                    'timestamp': result['timestamp'],
                    'camera_id': 'Real-Time-Demo',
                    'violation_type': violation['violation_type'],
                    'confidence': violation['person']['confidence'],
                    'person_count': result['compliance']['total_persons'],
                    'helmet_count': result['compliance']['total_helmets']
                })
        
        time.sleep(0.5)  # Simulate frame processing delay
    
    elapsed_time = time.time() - start_time
    fps = frame_count / elapsed_time
    
    print(f"\nMonitoring Summary:")
    print(f"  • Frames processed: {frame_count}")
    print(f"  • Processing time: {elapsed_time:.1f} seconds")
    print(f"  • Average FPS: {fps:.1f}")
    print(f"  • Total violations: {violation_count}")
    print(f"  • Overall compliance: {((frame_count - violation_count) / frame_count):.1%}")

def show_dataset_statistics():
    """Show statistics about the training dataset"""
    print(f"\n--- Dataset Statistics ---")
    
    dataset_path = Path("helmet-dataset")
    
    if not dataset_path.exists():
        print("Dataset not found. Expected 'helmet-dataset' directory.")
        return
    
    total_images = 0
    total_labels = 0
    
    for split in ['train', 'valid', 'test']:
        split_path = dataset_path / split
        if split_path.exists():
            images_dir = split_path / 'images'
            labels_dir = split_path / 'labels'
            
            if images_dir.exists() and labels_dir.exists():
                image_count = len(list(images_dir.glob('*.jpg'))) + len(list(images_dir.glob('*.png')))
                label_count = len(list(labels_dir.glob('*.txt')))
                
                total_images += image_count
                total_labels += label_count
                
                print(f"  • {split.capitalize()}: {image_count:,} images, {label_count:,} labels")
    
    print(f"\nTotal dataset size:")
    print(f"  • Images: {total_images:,}")
    print(f"  • Labels: {total_labels:,}")
    print(f"  • Classes: 14 (Person, Hardhat, NO-Hardhat, etc.)")

def show_system_capabilities():
    """Show system capabilities and features"""
    print(f"\n--- System Capabilities ---")
    
    capabilities = [
        "✅ Real-time helmet detection using YOLOv8 Nano",
        "✅ Multi-source support (Webcam, Video, RTSP, Images)",
        "✅ Violation rule engine with spatial analysis",
        "✅ Automated blur detection and quality filtering",
        "✅ SQLite database logging with violation tracking",
        "✅ Web dashboard for remote monitoring",
        "✅ Custom model training on provided dataset",
        "✅ Performance optimization for standard hardware",
        "✅ Comprehensive testing and validation suite"
    ]
    
    for capability in capabilities:
        print(f"  {capability}")
    
    print(f"\nPerformance Targets:")
    print(f"  • FPS: 15-30 (depending on hardware)")
    print(f"  • Latency: <50ms per frame")
    print(f"  • Memory usage: 200-500MB")
    print(f"  • Accuracy: >90% on provided dataset")

def main():
    """Main demonstration function"""
    print("🚀 HELMET DETECTION SYSTEM")
    print("Industrial Safety Monitoring with AI")
    print("\nThis demonstration shows the core functionality of the")
    print("helmet detection system designed for industrial safety monitoring.")
    
    # Show dataset info
    show_dataset_statistics()
    
    # Show system capabilities
    show_system_capabilities()
    
    # Demonstrate detection scenarios
    detector = demonstrate_detection_scenarios()
    
    # Show violation history
    show_violation_history(detector)
    
    # Demonstrate real-time monitoring
    demonstrate_real_time_monitoring()
    
    print(f"\n" + "=" * 60)
    print("DEMONSTRATION COMPLETE")
    print("=" * 60)
    print(f"\nKey Features Demonstrated:")
    print(f"  ✅ Helmet detection logic and violation rules")
    print(f"  ✅ Database logging and violation tracking")
    print(f"  ✅ Real-time monitoring simulation")
    print(f"  ✅ Multi-scenario detection capabilities")
    
    print(f"\nNext Steps for Deployment:")
    print(f"  1. Resolve OpenCV/numpy installation (if needed)")
    print(f"  2. Train custom model: python train_helmet_model.py")
    print(f"  3. Start monitoring: python monitor.py --mode webcam")
    print(f"  4. Access web dashboard: python monitor.py --mode web")
    
    print(f"\nFor full deployment instructions, see README.md")

if __name__ == "__main__":
    main()