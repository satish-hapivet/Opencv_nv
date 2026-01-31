"""
Real-time Helmet Detection Monitoring System
Supports webcam, video files, RTSP streams, and image processing

Author: Safety AI System  
Date: 2026-01-30
"""

import cv2
import numpy as np
import argparse
from pathlib import Path
import time
import threading
from queue import Queue
from flask import Flask, render_template, Response, jsonify
import json
import base64
from helmet_detector import HelmetDetector
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VideoProcessor:
    """Handles video processing from various sources"""
    
    def __init__(self, detector: HelmetDetector):
        self.detector = detector
        self.frame_queue = Queue(maxsize=30)
        self.result_queue = Queue(maxsize=30)
        self.running = False
        self.fps_counter = 0
        self.fps_start_time = time.time()
        self.current_fps = 0
        
    def calculate_fps(self):
        """Calculate current FPS"""
        self.fps_counter += 1
        if self.fps_counter % 30 == 0:  # Update every 30 frames
            current_time = time.time()
            self.current_fps = 30 / (current_time - self.fps_start_time)
            self.fps_start_time = current_time
    
    def process_frames(self):
        """Process frames from queue in separate thread"""
        while self.running:
            try:
                if not self.frame_queue.empty():
                    frame, timestamp, camera_id = self.frame_queue.get(timeout=1)
                    result = self.detector.process_frame(frame, camera_id)
                    result['fps'] = self.current_fps
                    result['frame_timestamp'] = timestamp
                    
                    if not self.result_queue.full():
                        self.result_queue.put(result)
                    
                    self.calculate_fps()
            except Exception as e:
                logger.error(f"Error processing frame: {e}")
    
    def add_frame(self, frame: np.ndarray, camera_id: str = "default"):
        """Add frame to processing queue"""
        timestamp = time.time()
        if not self.frame_queue.full():
            self.frame_queue.put((frame, timestamp, camera_id))
    
    def get_result(self):
        """Get latest processing result"""
        if not self.result_queue.empty():
            return self.result_queue.get()
        return None
    
    def start(self):
        """Start processing thread"""
        self.running = True
        self.processing_thread = threading.Thread(target=self.process_frames)
        self.processing_thread.start()
        logger.info("Video processor started")
    
    def stop(self):
        """Stop processing thread"""
        self.running = False
        if hasattr(self, 'processing_thread'):
            self.processing_thread.join()
        logger.info("Video processor stopped")

class RTSPStreamHandler:
    """Handles RTSP stream connections"""
    
    def __init__(self, rtsp_url: str, camera_id: str):
        self.rtsp_url = rtsp_url
        self.camera_id = camera_id
        self.cap = None
        self.running = False
        
    def connect(self):
        """Connect to RTSP stream"""
        try:
            self.cap = cv2.VideoCapture(self.rtsp_url)
            if self.cap.isOpened():
                logger.info(f"Connected to RTSP stream: {self.rtsp_url}")
                return True
            else:
                logger.error(f"Failed to connect to RTSP stream: {self.rtsp_url}")
                return False
        except Exception as e:
            logger.error(f"RTSP connection error: {e}")
            return False
    
    def read_frame(self):
        """Read frame from RTSP stream"""
        if self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            return ret, frame
        return False, None
    
    def release(self):
        """Release RTSP connection"""
        if self.cap:
            self.cap.release()
            logger.info(f"Released RTSP stream: {self.camera_id}")

class HelmetMonitoringSystem:
    """Main monitoring system"""
    
    def __init__(self, model_path: str = "yolov8n.pt"):
        self.detector = HelmetDetector(model_path)
        self.processor = VideoProcessor(self.detector)
        self.streams = {}
        self.monitoring_stats = {
            'total_frames': 0,
            'violations_detected': 0,
            'uptime_start': time.time()
        }
        
    def process_webcam(self, camera_index: int = 0):
        """Process webcam feed"""
        cap = cv2.VideoCapture(camera_index)
        if not cap.isOpened():
            logger.error(f"Cannot open webcam {camera_index}")
            return
        
        logger.info(f"Starting webcam monitoring on camera {camera_index}")
        self.processor.start()
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                self.processor.add_frame(frame, f"webcam_{camera_index}")
                self.monitoring_stats['total_frames'] += 1
                
                # Get and display results
                result = self.processor.get_result()
                if result and result['status'] == 'processed':
                    if result['compliance']['violations']:
                        self.monitoring_stats['violations_detected'] += len(result['compliance']['violations'])
                    
                    cv2.imshow('Helmet Detection', result['annotated_frame'])
                    
                    # Display stats
                    self.print_stats(result)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                    
        finally:
            cap.release()
            cv2.destroyAllWindows()
            self.processor.stop()
    
    def process_video_file(self, video_path: str):
        """Process video file"""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            logger.error(f"Cannot open video file: {video_path}")
            return
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        logger.info(f"Processing video: {video_path} ({total_frames} frames, {fps} FPS)")
        self.processor.start()
        
        frame_count = 0
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                self.processor.add_frame(frame, f"video_{Path(video_path).stem}")
                self.monitoring_stats['total_frames'] += 1
                frame_count += 1
                
                # Get and display results
                result = self.processor.get_result()
                if result and result['status'] == 'processed':
                    if result['compliance']['violations']:
                        self.monitoring_stats['violations_detected'] += len(result['compliance']['violations'])
                    
                    cv2.imshow('Helmet Detection', result['annotated_frame'])
                    
                    # Display progress
                    progress = (frame_count / total_frames) * 100
                    print(f"Progress: {progress:.1f}% ({frame_count}/{total_frames})", end='\r')
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                    
        finally:
            cap.release()
            cv2.destroyAllWindows()
            self.processor.stop()
    
    def process_rtsp_stream(self, rtsp_url: str, camera_id: str):
        """Process RTSP stream"""
        stream = RTSPStreamHandler(rtsp_url, camera_id)
        if not stream.connect():
            return
        
        self.streams[camera_id] = stream
        logger.info(f"Starting RTSP monitoring for {camera_id}")
        self.processor.start()
        
        try:
            while True:
                ret, frame = stream.read_frame()
                if not ret:
                    logger.warning(f"Lost connection to {camera_id}, attempting reconnect...")
                    stream.release()
                    time.sleep(5)
                    if not stream.connect():
                        break
                    continue
                
                self.processor.add_frame(frame, camera_id)
                self.monitoring_stats['total_frames'] += 1
                
                # Get and display results
                result = self.processor.get_result()
                if result and result['status'] == 'processed':
                    if result['compliance']['violations']:
                        self.monitoring_stats['violations_detected'] += len(result['compliance']['violations'])
                    
                    cv2.imshow(f'Helmet Detection - {camera_id}', result['annotated_frame'])
                    
                    # Display stats
                    self.print_stats(result)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                    
        finally:
            stream.release()
            cv2.destroyAllWindows()
            self.processor.stop()
    
    def process_image(self, image_path: str):
        """Process single image"""
        image = cv2.imread(image_path)
        if image is None:
            logger.error(f"Cannot load image: {image_path}")
            return
        
        logger.info(f"Processing image: {image_path}")
        result = self.detector.process_frame(image, f"image_{Path(image_path).stem}")
        
        if result['status'] == 'processed':
            # Display results
            cv2.imshow('Helmet Detection', result['annotated_frame'])
            
            # Print summary
            compliance = result['compliance']
            print(f"\n--- Detection Summary ---")
            print(f"Persons detected: {compliance['total_persons']}")
            print(f"Helmets detected: {compliance['total_helmets']}")
            print(f"Violations: {len(compliance['violations'])}")
            print(f"Compliance rate: {compliance['compliance_rate']:.1%}")
            
            if compliance['violations']:
                print("\nViolation Details:")
                for i, violation in enumerate(compliance['violations'], 1):
                    print(f"  {i}. {violation['message']}")
            
            cv2.waitKey(0)
            cv2.destroyAllWindows()
    
    def print_stats(self, result):
        """Print monitoring statistics"""
        uptime = time.time() - self.monitoring_stats['uptime_start']
        uptime_hours = uptime / 3600
        
        print(f"\n--- Monitoring Stats ---")
        print(f"FPS: {result.get('fps', 0):.1f}")
        print(f"Total Frames: {self.monitoring_stats['total_frames']}")
        print(f"Violations Detected: {self.monitoring_stats['violations_detected']}")
        print(f"Uptime: {uptime_hours:.1f} hours")
        print(f"Current: Persons={result['compliance']['total_persons']}, Helmets={result['compliance']['total_helmets']}, Violations={len(result['compliance']['violations'])}")

# Flask web interface for remote monitoring
app = Flask(__name__)
monitoring_system = None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/stats')
def api_stats():
    if monitoring_system:
        stats = monitoring_system.monitoring_stats.copy()
        stats['uptime'] = time.time() - stats['uptime_start']
        return jsonify(stats)
    return jsonify({'error': 'Monitoring system not initialized'})

@app.route('/api/violations')
def api_violations():
    if monitoring_system:
        violations = monitoring_system.detector.violation_logger.get_violations(50)
        return jsonify(violations)
    return jsonify([])

def create_web_interface_template():
    """Create basic HTML template for web interface"""
    template_dir = Path("templates")
    template_dir.mkdir(exist_ok=True)
    
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Helmet Detection Monitoring</title>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; }
            .dashboard { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
            .card { border: 1px solid #ddd; padding: 15px; border-radius: 5px; }
            .violation { background-color: #ffebee; border-left: 4px solid #f44336; margin: 10px 0; padding: 10px; }
            .stats { background-color: #e3f2fd; border-left: 4px solid #2196f3; margin: 10px 0; padding: 10px; }
        </style>
    </head>
    <body>
        <h1>Safety Helmet Detection Monitoring System</h1>
        
        <div class="dashboard">
            <div class="card">
                <h3>Current Statistics</h3>
                <div id="stats"></div>
            </div>
            
            <div class="card">
                <h3>Recent Violations</h3>
                <div id="violations"></div>
            </div>
        </div>
        
        <script>
            function updateStats() {
                fetch('/api/stats')
                    .then(response => response.json())
                    .then(data => {
                        const statsDiv = document.getElementById('stats');
                        statsDiv.innerHTML = `
                            <div class="stats">
                                <strong>Total Frames:</strong> ${data.total_frames}<br>
                                <strong>Violations Detected:</strong> ${data.violations_detected}<br>
                                <strong>Uptime:</strong> ${(data.uptime / 3600).toFixed(1)} hours
                            </div>
                        `;
                    });
            }
            
            function updateViolations() {
                fetch('/api/violations')
                    .then(response => response.json())
                    .then(data => {
                        const violationsDiv = document.getElementById('violations');
                        violationsDiv.innerHTML = data.slice(0, 10).map(violation => `
                            <div class="violation">
                                <strong>${violation.timestamp}</strong><br>
                                Camera: ${violation.camera_id}<br>
                                Type: ${violation.violation_type}<br>
                                Confidence: ${(violation.confidence * 100).toFixed(1)}%
                            </div>
                        `).join('');
                    });
            }
            
            // Update every 5 seconds
            setInterval(() => {
                updateStats();
                updateViolations();
            }, 5000);
            
            // Initial load
            updateStats();
            updateViolations();
        </script>
    </body>
    </html>
    """
    
    with open(template_dir / "index.html", "w") as f:
        f.write(html_content)

def main():
    """Main function to handle command line arguments"""
    parser = argparse.ArgumentParser(description='Helmet Detection Monitoring System')
    parser.add_argument('--mode', choices=['webcam', 'video', 'rtsp', 'image', 'web'], 
                       required=True, help='Monitoring mode')
    parser.add_argument('--source', help='Source path/URL (camera index for webcam)')
    parser.add_argument('--camera-id', default='default', help='Camera identifier')
    parser.add_argument('--model', default='yolov8n.pt', help='Model path')
    parser.add_argument('--port', type=int, default=5000, help='Web interface port')
    
    args = parser.parse_args()
    
    # Initialize monitoring system
    global monitoring_system
    monitoring_system = HelmetMonitoringSystem(args.model)
    
    if args.mode == 'webcam':
        camera_index = int(args.source) if args.source else 0
        monitoring_system.process_webcam(camera_index)
        
    elif args.mode == 'video':
        if not args.source:
            logger.error("Video path required for video mode")
            return
        monitoring_system.process_video_file(args.source)
        
    elif args.mode == 'rtsp':
        if not args.source:
            logger.error("RTSP URL required for RTSP mode")
            return
        monitoring_system.process_rtsp_stream(args.source, args.camera_id)
        
    elif args.mode == 'image':
        if not args.source:
            logger.error("Image path required for image mode")
            return
        monitoring_system.process_image(args.source)
        
    elif args.mode == 'web':
        create_web_interface_template()
        logger.info(f"Starting web interface on port {args.port}")
        app.run(host='0.0.0.0', port=args.port, debug=False)

if __name__ == "__main__":
    main()