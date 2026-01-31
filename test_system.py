"""
Test Suite for Helmet Detection System
Tests all components and validates performance

Author: Safety AI System
Date: 2026-01-30
"""

import cv2
import numpy as np
import time
import os
from pathlib import Path
import unittest
import tempfile
import shutil
from helmet_detector import HelmetDetector, BlurDetector, ViolationLogger
from monitor import HelmetMonitoringSystem
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestBlurDetector(unittest.TestCase):
    """Test blur detection functionality"""
    
    def setUp(self):
        self.blur_detector = BlurDetector(threshold=100.0)
    
    def test_sharp_image(self):
        """Test with sharp image"""
        # Create a sharp test image with high frequency content
        image = np.zeros((480, 640, 3), dtype=np.uint8)
        # Add checkerboard pattern for high frequency content
        for i in range(0, 480, 20):
            for j in range(0, 640, 20):
                if (i//20 + j//20) % 2:
                    image[i:i+20, j:j+20] = 255
        
        self.assertFalse(self.blur_detector.is_blurry(image))
    
    def test_blurry_image(self):
        """Test with blurry image"""
        # Create a blurry test image
        image = np.ones((480, 640, 3), dtype=np.uint8) * 128
        # Add gaussian noise to simulate blur
        noise = np.random.normal(0, 5, (480, 640, 3))
        image = np.clip(image + noise, 0, 255).astype(np.uint8)
        
        self.assertTrue(self.blur_detector.is_blurry(image))

class TestViolationLogger(unittest.TestCase):
    """Test violation logging functionality"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_violations.db")
        self.logger = ViolationLogger(self.db_path)
    
    def tearDown(self):
        shutil.rmtree(self.temp_dir)
    
    def test_log_violation(self):
        """Test logging a violation"""
        violation_data = {
            'timestamp': '2026-01-30 12:00:00',
            'camera_id': 'test_camera',
            'violation_type': 'NO_HELMET',
            'confidence': 0.85,
            'person_count': 1,
            'helmet_count': 0,
            'details': {'severity': 'HIGH'}
        }
        
        self.logger.log_violation(violation_data)
        violations = self.logger.get_violations(10)
        
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0]['camera_id'], 'test_camera')
        self.assertEqual(violations[0]['violation_type'], 'NO_HELMET')

class TestHelmetDetector(unittest.TestCase):
    """Test helmet detection functionality"""
    
    def setUp(self):
        self.detector = HelmetDetector(confidence_threshold=0.5)
    
    def test_model_loading(self):
        """Test that model loads correctly"""
        self.assertIsNotNone(self.detector.model)
    
    def test_class_mappings(self):
        """Test class ID mappings"""
        self.assertEqual(self.detector.person_class_id, 11)
        self.assertEqual(self.detector.hardhat_class_id, 3)
        self.assertEqual(self.detector.no_hardhat_class_id, 8)
    
    def test_overlap_calculation(self):
        """Test bounding box overlap calculation"""
        box1 = [10, 10, 50, 50]  # 40x40 box
        box2 = [30, 30, 70, 70]  # 40x40 box, 20x20 overlap
        
        overlap = self.detector.calculate_overlap(box1, box2)
        expected_overlap = 400 / (1600 + 1600 - 400)  # intersection / union
        
        self.assertAlmostEqual(overlap, expected_overlap, places=3)
    
    def test_no_overlap(self):
        """Test non-overlapping boxes"""
        box1 = [0, 0, 10, 10]
        box2 = [20, 20, 30, 30]
        
        overlap = self.detector.calculate_overlap(box1, box2)
        self.assertEqual(overlap, 0.0)
    
    def test_frame_processing(self):
        """Test basic frame processing"""
        # Create test frame
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        result = self.detector.process_frame(frame, "test_camera")
        
        self.assertIn('status', result)
        self.assertIn('timestamp', result)

class PerformanceTest:
    """Performance testing for the detection system"""
    
    def __init__(self):
        self.detector = HelmetDetector()
        self.test_frames = []
        self.generate_test_frames()
    
    def generate_test_frames(self, num_frames=100):
        """Generate test frames for performance testing"""
        logger.info(f"Generating {num_frames} test frames...")
        
        for i in range(num_frames):
            # Create random test frame
            frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
            self.test_frames.append(frame)
    
    def test_fps_performance(self):
        """Test FPS performance"""
        logger.info("Testing FPS performance...")
        
        start_time = time.time()
        processed_frames = 0
        
        for frame in self.test_frames:
            result = self.detector.process_frame(frame)
            if result['status'] == 'processed':
                processed_frames += 1
        
        end_time = time.time()
        total_time = end_time - start_time
        fps = processed_frames / total_time
        
        logger.info(f"Processed {processed_frames} frames in {total_time:.2f}s")
        logger.info(f"Average FPS: {fps:.2f}")
        
        return fps
    
    def test_memory_usage(self):
        """Test memory usage during processing"""
        import psutil
        import gc
        
        process = psutil.Process()
        
        # Measure baseline memory
        gc.collect()
        baseline_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Process frames
        for frame in self.test_frames[:50]:  # Test with 50 frames
            self.detector.process_frame(frame)
        
        # Measure peak memory
        gc.collect()
        peak_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        memory_increase = peak_memory - baseline_memory
        
        logger.info(f"Baseline memory: {baseline_memory:.2f} MB")
        logger.info(f"Peak memory: {peak_memory:.2f} MB")
        logger.info(f"Memory increase: {memory_increase:.2f} MB")
        
        return memory_increase

class DatasetValidationTest:
    """Validate the provided dataset"""
    
    def __init__(self, dataset_path="helmet-dataset"):
        self.dataset_path = Path(dataset_path)
    
    def validate_dataset_structure(self):
        """Validate dataset directory structure"""
        logger.info("Validating dataset structure...")
        
        required_dirs = ['train', 'valid', 'test']
        issues = []
        
        for dir_name in required_dirs:
            dir_path = self.dataset_path / dir_name
            if not dir_path.exists():
                issues.append(f"Missing directory: {dir_path}")
                continue
            
            images_dir = dir_path / 'images'
            labels_dir = dir_path / 'labels'
            
            if not images_dir.exists():
                issues.append(f"Missing images directory: {images_dir}")
            if not labels_dir.exists():
                issues.append(f"Missing labels directory: {labels_dir}")
            
            # Count files
            if images_dir.exists() and labels_dir.exists():
                image_files = list(images_dir.glob('*.jpg')) + list(images_dir.glob('*.png'))
                label_files = list(labels_dir.glob('*.txt'))
                
                logger.info(f"{dir_name}: {len(image_files)} images, {len(label_files)} labels")
        
        if issues:
            logger.error("Dataset structure issues:")
            for issue in issues:
                logger.error(f"  - {issue}")
            return False
        
        logger.info("Dataset structure is valid")
        return True
    
    def validate_label_format(self):
        """Validate label file format"""
        logger.info("Validating label format...")
        
        issues = []
        sample_count = 0
        
        for split in ['train', 'valid', 'test']:
            labels_dir = self.dataset_path / split / 'labels'
            if not labels_dir.exists():
                continue
            
            for label_file in list(labels_dir.glob('*.txt'))[:10]:  # Check first 10 files
                try:
                    with open(label_file, 'r') as f:
                        lines = f.readlines()
                    
                    for line_num, line in enumerate(lines, 1):
                        parts = line.strip().split()
                        if len(parts) < 5:
                            issues.append(f"{label_file}:{line_num} - Invalid format")
                            continue
                        
                        class_id = int(parts[0])
                        coords = [float(x) for x in parts[1:5]]
                        
                        # Check coordinate ranges
                        for coord in coords:
                            if coord < 0 or coord > 1:
                                issues.append(f"{label_file}:{line_num} - Coordinates out of range")
                    
                    sample_count += 1
                    
                except Exception as e:
                    issues.append(f"{label_file} - Error reading file: {e}")
        
        logger.info(f"Validated {sample_count} label files")
        
        if issues:
            logger.warning(f"Found {len(issues)} label format issues (showing first 10):")
            for issue in issues[:10]:
                logger.warning(f"  - {issue}")
        else:
            logger.info("Label format is valid")
        
        return len(issues) == 0

class IntegrationTest:
    """Test full system integration"""
    
    def __init__(self):
        self.monitoring_system = HelmetMonitoringSystem()
    
    def test_image_processing(self):
        """Test processing of sample images from dataset"""
        logger.info("Testing image processing...")
        
        dataset_path = Path("helmet-dataset")
        test_images_dir = dataset_path / "test" / "images"
        
        if not test_images_dir.exists():
            logger.warning("No test images found, skipping image processing test")
            return False
        
        # Test with first 5 images
        test_images = list(test_images_dir.glob('*.jpg'))[:5]
        
        if not test_images:
            logger.warning("No JPG test images found")
            return False
        
        success_count = 0
        
        for image_path in test_images:
            try:
                image = cv2.imread(str(image_path))
                if image is None:
                    logger.warning(f"Could not load image: {image_path}")
                    continue
                
                result = self.monitoring_system.detector.process_frame(image, "test")
                
                if result['status'] == 'processed':
                    success_count += 1
                    logger.info(f"Processed {image_path.name}: "
                               f"{result['compliance']['total_persons']} persons, "
                               f"{result['compliance']['total_helmets']} helmets, "
                               f"{len(result['compliance']['violations'])} violations")
                
            except Exception as e:
                logger.error(f"Error processing {image_path}: {e}")
        
        logger.info(f"Successfully processed {success_count}/{len(test_images)} test images")
        return success_count > 0

def run_all_tests():
    """Run all test suites"""
    logger.info("Starting comprehensive test suite...")
    
    # Unit tests
    logger.info("\n=== Running Unit Tests ===")
    unittest.main(argv=[''], exit=False, verbosity=2)
    
    # Dataset validation
    logger.info("\n=== Validating Dataset ===")
    dataset_validator = DatasetValidationTest()
    dataset_validator.validate_dataset_structure()
    dataset_validator.validate_label_format()
    
    # Performance tests
    logger.info("\n=== Running Performance Tests ===")
    perf_test = PerformanceTest()
    fps = perf_test.test_fps_performance()
    memory_usage = perf_test.test_memory_usage()
    
    # Integration tests
    logger.info("\n=== Running Integration Tests ===")
    integration_test = IntegrationTest()
    integration_test.test_image_processing()
    
    # Summary
    logger.info("\n=== Test Summary ===")
    logger.info(f"Performance: {fps:.2f} FPS average")
    logger.info(f"Memory usage increase: {memory_usage:.2f} MB")
    logger.info("All tests completed!")

if __name__ == "__main__":
    run_all_tests()