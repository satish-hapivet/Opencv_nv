"""
Training Script for Helmet Detection Model
Fine-tunes YOLOv8 on the provided helmet detection dataset

Author: Safety AI System
Date: 2026-01-30
"""

import os
from ultralytics import YOLO
import yaml
import shutil
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HelmetModelTrainer:
    """Handles training of custom helmet detection model"""
    
    def __init__(self, 
                 dataset_path: str = "helmet-dataset",
                 model_name: str = "yolov8n.pt"):
        """
        Initialize trainer
        
        Args:
            dataset_path: Path to dataset directory
            model_name: Base model to use for training
        """
        self.dataset_path = Path(dataset_path)
        self.model_name = model_name
        self.model = None
        
    def verify_dataset_structure(self) -> bool:
        """Verify that dataset has correct structure"""
        required_dirs = ['train', 'valid', 'test']
        required_subdirs = ['images', 'labels']
        
        for dir_name in required_dirs:
            dir_path = self.dataset_path / dir_name
            if not dir_path.exists():
                logger.error(f"Missing directory: {dir_path}")
                return False
            
            for subdir in required_subdirs:
                subdir_path = dir_path / subdir
                if not subdir_path.exists():
                    logger.error(f"Missing subdirectory: {subdir_path}")
                    return False
        
        data_yaml = self.dataset_path / "data.yaml"
        if not data_yaml.exists():
            logger.error(f"Missing data.yaml file: {data_yaml}")
            return False
        
        logger.info("Dataset structure verified successfully")
        return True
    
    def create_custom_data_yaml(self) -> str:
        """Create custom data.yaml for focused helmet detection"""
        custom_data = {
            'train': str(self.dataset_path / 'train' / 'images'),
            'val': str(self.dataset_path / 'valid' / 'images'),
            'test': str(self.dataset_path / 'test' / 'images'),
            'nc': 3,  # Only 3 classes for our simplified model
            'names': ['Person', 'Helmet', 'No-Helmet']
        }
        
        custom_yaml_path = self.dataset_path / "custom_data.yaml"
        with open(custom_yaml_path, 'w') as f:
            yaml.dump(custom_data, f)
        
        logger.info(f"Created custom data.yaml at {custom_yaml_path}")
        return str(custom_yaml_path)
    
    def convert_labels_to_custom_format(self):
        """
        Convert original dataset labels to simplified format
        Mapping: Person (11) -> 0, Hardhat (3) -> 1, NO-Hardhat (8) -> 2
        """
        class_mapping = {
            11: 0,  # Person -> Person
            3: 1,   # Hardhat -> Helmet  
            8: 2    # NO-Hardhat -> No-Helmet
        }
        
        for split in ['train', 'valid', 'test']:
            labels_dir = self.dataset_path / split / 'labels'
            if not labels_dir.exists():
                continue
            
            converted_count = 0
            for label_file in labels_dir.glob('*.txt'):
                try:
                    with open(label_file, 'r') as f:
                        lines = f.readlines()
                    
                    new_lines = []
                    for line in lines:
                        parts = line.strip().split()
                        if len(parts) >= 5:
                            old_class_id = int(parts[0])
                            if old_class_id in class_mapping:
                                new_class_id = class_mapping[old_class_id]
                                new_line = f"{new_class_id} {' '.join(parts[1:])}\n"
                                new_lines.append(new_line)
                    
                    # Only keep labels that we mapped
                    if new_lines:
                        with open(label_file, 'w') as f:
                            f.writelines(new_lines)
                        converted_count += 1
                    else:
                        # Remove image and label files that don't contain our classes
                        image_file = self.dataset_path / split / 'images' / (label_file.stem + '.jpg')
                        if image_file.exists():
                            image_file.unlink()
                        label_file.unlink()
                
                except Exception as e:
                    logger.warning(f"Error processing {label_file}: {e}")
            
            logger.info(f"Converted {converted_count} label files in {split} split")
    
    def train_model(self, 
                   epochs: int = 100,
                   img_size: int = 640,
                   batch_size: int = 16,
                   patience: int = 50):
        """
        Train the helmet detection model
        
        Args:
            epochs: Number of training epochs
            img_size: Image size for training
            batch_size: Batch size
            patience: Early stopping patience
        """
        if not self.verify_dataset_structure():
            raise ValueError("Dataset structure verification failed")
        
        # Convert labels to our custom format
        logger.info("Converting labels to custom format...")
        self.convert_labels_to_custom_format()
        
        # Create custom data.yaml
        data_yaml_path = self.create_custom_data_yaml()
        
        # Load base model
        self.model = YOLO(self.model_name)
        
        # Train the model
        logger.info(f"Starting training with {epochs} epochs...")
        results = self.model.train(
            data=data_yaml_path,
            epochs=epochs,
            imgsz=img_size,
            batch=batch_size,
            patience=patience,
            save_period=10,  # Save checkpoint every 10 epochs
            device='auto',  # Use GPU if available
            workers=4,
            verbose=True,
            name='helmet_detection_custom'
        )
        
        logger.info("Training completed!")
        return results
    
    def validate_model(self):
        """Validate the trained model"""
        if self.model is None:
            logger.error("No model found. Please train first.")
            return None
        
        logger.info("Validating model...")
        results = self.model.val()
        
        logger.info(f"Validation mAP50: {results.box.map50:.4f}")
        logger.info(f"Validation mAP50-95: {results.box.map:.4f}")
        
        return results
    
    def export_model(self, format_list=['onnx', 'torchscript']):
        """Export model to different formats for deployment"""
        if self.model is None:
            logger.error("No model found. Please train first.")
            return
        
        logger.info("Exporting model...")
        for format_name in format_list:
            try:
                self.model.export(format=format_name)
                logger.info(f"Model exported to {format_name} format")
            except Exception as e:
                logger.error(f"Failed to export to {format_name}: {e}")
    
    def test_model_inference(self, test_image_path: str = None):
        """Test model inference on a sample image"""
        if self.model is None:
            logger.error("No model found. Please train first.")
            return
        
        if test_image_path is None:
            # Use first image from test set
            test_images_dir = self.dataset_path / 'test' / 'images'
            test_images = list(test_images_dir.glob('*.jpg'))
            if test_images:
                test_image_path = str(test_images[0])
            else:
                logger.error("No test images found")
                return
        
        logger.info(f"Testing inference on: {test_image_path}")
        results = self.model(test_image_path)
        
        # Save annotated image
        annotated_image = results[0].plot()
        import cv2
        cv2.imwrite("test_inference_result.jpg", annotated_image)
        logger.info("Test inference result saved as 'test_inference_result.jpg'")
        
        return results

def main():
    """Main training pipeline"""
    trainer = HelmetModelTrainer()
    
    # Train the model
    try:
        results = trainer.train_model(epochs=100, batch_size=8)  # Reduced batch size for better compatibility
        
        # Validate the trained model
        validation_results = trainer.validate_model()
        
        # Test inference
        trainer.test_model_inference()
        
        # Export model
        trainer.export_model(['onnx'])
        
        logger.info("Training pipeline completed successfully!")
        
    except Exception as e:
        logger.error(f"Training failed: {e}")
        raise

if __name__ == "__main__":
    main()