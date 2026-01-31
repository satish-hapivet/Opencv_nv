# Helmet Detection System for Industrial Safety

A comprehensive real-time safety monitoring system that automatically detects whether workers are wearing safety helmets using YOLOv8 Nano for high-speed, low-latency inference.

## 🎯 Features

- **Real-time Detection**: High-speed helmet detection using YOLOv8 Nano
- **Multi-source Support**: Webcam, video files, RTSP streams, and static images
- **Violation Rule Engine**: Smart logic to detect safety violations
- **Data Quality Control**: Automatic blur detection and frame filtering
- **Alerting & Logging**: SQLite database logging with violation tracking
- **Web Dashboard**: Real-time monitoring interface
- **Performance Optimized**: Designed for standard hardware deployment

## 🏗️ System Architecture

```
Input Sources → Frame Processing → YOLOv8 Detection → Violation Engine → Alerts/Logging
     ↓                ↓                ↓                ↓                ↓
  - Webcam        Blur Filter     Object Detection   Rule Checks    Database Log
  - Video File    Quality Check   Person/Helmet ID   Compliance     Web Dashboard  
  - RTSP Stream   Preprocessing   Confidence Score   Rate Calc      Screenshots
  - Image Upload  Frame Queue     Bounding Boxes     Violations     Notifications
```

## 🚀 Quick Start

### 1. Installation

```bash
# Clone or download the project
cd helmet_detectionv8

# Install dependencies
pip install ultralytics opencv-python numpy matplotlib pillow flask

# Verify installation
python test_system.py
```

### 2. Basic Usage

#### Process Webcam Feed
```bash
python monitor.py --mode webcam --source 0
```

#### Process Video File
```bash
python monitor.py --mode video --source path/to/video.mp4
```

#### Process RTSP Stream
```bash
python monitor.py --mode rtsp --source rtmp://camera-ip/stream --camera-id "Camera-01"
```

#### Process Single Image
```bash
python monitor.py --mode image --source path/to/image.jpg
```

#### Start Web Dashboard
```bash
python monitor.py --mode web --port 5000
# Open http://localhost:5000 in browser
```

### 3. Model Training (Optional)

Train a custom model on the provided dataset:

```bash
python train_helmet_model.py
```

This will:
- Convert the dataset to simplified 3-class format (Person, Helmet, No-Helmet)
- Train YOLOv8n on the dataset for 100 epochs
- Save the trained model for deployment

## 📁 Project Structure

```
helmet_detectionv8/
├── helmet_detector.py      # Core detection engine
├── monitor.py             # Real-time monitoring system
├── train_helmet_model.py  # Model training script
├── test_system.py         # Comprehensive test suite
├── config.py             # Configuration settings
├── yolov8n.pt           # Pre-trained YOLOv8 nano model
├── helmet-dataset/       # Training dataset
│   ├── data.yaml
│   ├── train/
│   ├── valid/
│   └── test/
├── templates/           # Web interface templates
├── violation_screenshots/  # Saved violation evidence
└── safety_violations.db   # SQLite violation log
```

## 🔧 Configuration

Edit `config.py` to customize:

- **Detection thresholds**: Confidence levels, overlap thresholds
- **Performance settings**: FPS limits, queue sizes, threading
- **Alert settings**: Email, webhook, sound notifications
- **Database settings**: Storage limits, cleanup intervals

## 📊 Violation Detection Logic

The system implements sophisticated violation detection:

1. **Object Detection**: Identifies persons and helmets in frame
2. **Spatial Analysis**: Calculates overlap between person and helmet bounding boxes
3. **Compliance Check**: Determines if each person has adequate helmet coverage
4. **Violation Flagging**: Logs violations with confidence scores and screenshots
5. **Alert Generation**: Triggers notifications based on configured rules

### Key Parameters:
- **Confidence Threshold**: 0.6 (adjustable)
- **Overlap Threshold**: 10% minimum overlap for compliance
- **Blur Filter**: Laplacian variance < 100 = rejected frame

## 🎛️ Web Dashboard Features

- Real-time statistics display
- Recent violations list with details
- Camera feed status monitoring
- Compliance rate tracking
- Historical violation trends

## 🧪 Testing

Run comprehensive tests:

```bash
python test_system.py
```

Tests include:
- Unit tests for all components
- Performance benchmarking (FPS, memory)
- Dataset validation
- Integration testing
- Sample image processing

## 📈 Performance Benchmarks

Typical performance on standard hardware:
- **FPS**: 15-30 FPS (depending on hardware)
- **Latency**: < 50ms per frame
- **Memory Usage**: ~200-500MB
- **Accuracy**: >90% on provided dataset

## 🎯 Use Cases

### Industrial Manufacturing
- Production line safety monitoring
- Assembly area compliance checks
- Warehouse operations oversight

### Construction Sites
- Site-wide safety enforcement
- Contractor compliance monitoring
- Real-time violation alerts

### Mining Operations
- Underground safety monitoring
- Surface operation surveillance
- Equipment operator safety

## 🛠️ Advanced Features

### Custom Training
```bash
# Train on custom dataset
python train_helmet_model.py --epochs 200 --batch-size 16
```

### RTSP Stream Monitoring
```bash
# Monitor multiple camera feeds
python monitor.py --mode rtsp --source rtsp://192.168.1.100:554/stream1 --camera-id "Gate-Camera"
```

### API Integration
```python
from helmet_detector import HelmetDetector

detector = HelmetDetector()
result = detector.process_frame(frame, camera_id="API-Camera")
```

## 🔍 Troubleshooting

### Common Issues:

**Low FPS Performance**:
- Reduce batch size in config
- Enable GPU acceleration
- Lower image resolution

**High Memory Usage**:
- Reduce queue sizes
- Enable frame skipping
- Process fewer concurrent streams

**False Positives**:
- Increase confidence threshold
- Adjust overlap threshold
- Retrain with more data

**Connectivity Issues**:
- Check camera permissions
- Verify network connectivity
- Test RTSP stream URLs

## 📝 Database Schema

Violations are stored in SQLite with the following schema:

```sql
CREATE TABLE violations (
    id INTEGER PRIMARY KEY,
    timestamp TEXT NOT NULL,
    camera_id TEXT,
    violation_type TEXT NOT NULL,
    confidence REAL,
    person_count INTEGER,
    helmet_count INTEGER,
    image_path TEXT,
    details TEXT
);
```

## 🚨 Safety Compliance

This system is designed to assist with safety monitoring but should not be the sole method of ensuring worker safety. Always maintain:

- Regular safety training programs
- Physical safety equipment inspections
- Human oversight and intervention protocols
- Backup safety monitoring systems

## 📚 Dataset Information

The provided dataset contains:
- **14 classes** including Person, Hardhat, NO-Hardhat
- **Train/Valid/Test splits** with images and YOLO format labels
- **Real-world industrial scenarios** for robust training
- **COCO format annotations** for easy integration

## 🤝 Contributing

To improve the system:
1. Add more training data for edge cases
2. Implement additional safety equipment detection
3. Enhance web dashboard features
4. Optimize performance for specific hardware

## 🔐 Security Considerations

- Secure database storage of violation data
- Encrypted transmission for RTSP streams
- Access control for web dashboard
- Privacy protection for recorded footage

## 📊 Monitoring & Analytics

The system provides:
- Real-time compliance rate calculation
- Historical trend analysis
- Violation pattern identification
- Performance metrics tracking

## 🎬 Example Output

When processing frames, the system provides:
- Annotated video with bounding boxes
- Violation alerts with confidence scores
- Compliance statistics and trends
- Screenshot evidence of violations

This comprehensive system ensures industrial safety through automated, reliable helmet detection with minimal hardware requirements and maximum accuracy.