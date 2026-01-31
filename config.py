"""
Configuration settings for Helmet Detection System
"""

# Model Configuration
MODEL_CONFIG = {
    'model_path': 'yolov8n.pt',
    'confidence_threshold': 0.6,
    'device': 'auto',  # 'cpu', 'cuda', or 'auto'
}

# Detection Configuration  
DETECTION_CONFIG = {
    'blur_threshold': 100.0,
    'overlap_threshold': 0.1,
    'violation_cooldown': 5.0,  # seconds
}

# Class Mappings (from dataset)
CLASS_MAPPINGS = {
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

# Target classes for helmet detection
TARGET_CLASSES = {
    'person': 11,
    'helmet': 3,
    'no_helmet': 8
}

# Database Configuration
DATABASE_CONFIG = {
    'db_path': 'C:\Users\Satish_hapivet\helmet_detectionv8\helmet-dataset',
    'max_violations_stored': 10000,
    'cleanup_interval_hours': 24
}

# Video Processing Configuration
VIDEO_CONFIG = {
    'frame_queue_size': 30,
    'result_queue_size': 30,
    'processing_threads': 1,
    'max_fps': 30,
    'frame_skip': 1  # Process every nth frame
}

# Alert Configuration
ALERT_CONFIG = {
    'enable_sound_alerts': False,
    'enable_email_alerts': False,
    'enable_webhook_alerts': False,
    'violation_threshold': 1,  # Minimum violations to trigger alert
    'alert_cooldown': 30  # seconds
}

# Web Interface Configuration
WEB_CONFIG = {
    'host': '0.0.0.0',
    'port': 5000,
    'debug': False,
    'auto_refresh_interval': 5000  # milliseconds
}

# Training Configuration
TRAINING_CONFIG = {
    'epochs': 100,
    'batch_size': 8,
    'image_size': 640,
    'patience': 50,
    'workers': 4,
    'learning_rate': 0.01,
    'weight_decay': 0.0005
}

# Logging Configuration
LOGGING_CONFIG = {
    'level': 'INFO',
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'file_path': 'helmet_detection.log',
    'max_file_size': 10 * 1024 * 1024,  # 10 MB
    'backup_count': 5
}