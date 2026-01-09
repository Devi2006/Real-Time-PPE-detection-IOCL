"""
RT-DETR PPE Detection Inference Module
Handles model loading, inference, and visualization
"""

import cv2
import numpy as np
import torch
from pathlib import Path
import json
import sys

# Add error handling for ultralytics import
try:
    from ultralytics import RTDETR
except ImportError as e:
    print(f"ERROR: ultralytics not installed. Run: pip install ultralytics")
    sys.exit(1)

class PPEDetector:
    """PPE Detection using RT-DETR model"""
    
    def __init__(self, model_path=None, device='auto', conf_threshold=0.5):
        """
        Initialize PPE Detector
        
        Args:
            model_path: Path to best.pt file (if None, uses models/rt_detr/best.pt)
            device: 'auto', 'cpu', or 'cuda'
            conf_threshold: Confidence threshold for detections
        """
        # Set default model path to best.pt in rt_detr folder
        if model_path is None:
            # Get the directory where this file is located
            script_dir = Path(__file__).parent
            model_path = script_dir / 'best.pt'
        
        self.model_path = Path(model_path)
        self.conf_threshold = conf_threshold
        
        # Auto-detect device
        if device == 'auto':
            self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        else:
            self.device = device
        
        # Initialize model placeholder
        self.model = None
        self.labels = {}
        
        # Load model
        self._load_model()
        
        # Load labels
        self._load_labels()
        
        print(f"✓ PPE Detector initialized on {self.device}")
        print(f"✓ Model: {self.model_path.name}")
        print(f"✓ Confidence threshold: {self.conf_threshold}")
    
    def _load_model(self):
        """Load RT-DETR model (best.pt)"""
        try:
            # Check if best.pt exists
            if not self.model_path.exists():
                raise FileNotFoundError(
                    f"Model file not found: {self.model_path}\n"
                    f"Expected location: models/rt_detr/best.pt\n"
                    f"Please ensure your trained model 'best.pt' is in the rt_detr folder."
                )
            
            # Verify file is not empty
            file_size = self.model_path.stat().st_size
            if file_size == 0:
                raise ValueError(f"Model file is empty: {self.model_path}")
            
            print(f"Loading model from: {self.model_path}")
            print(f"Model size: {file_size / (1024*1024):.2f} MB")
            
            # Load RTDETR model with best.pt
            self.model = RTDETR(str(self.model_path))
            
            # Move to device
            self.model.to(self.device)
            
            # Verify model is loaded
            if self.model is None:
                raise RuntimeError("Model loaded but returned None")
            
            print(f"✓ Model loaded successfully from best.pt")
            print(f"✓ Running on: {self.device}")
            
        except FileNotFoundError as e:
            print(f"✗ MODEL FILE NOT FOUND!")
            print(f"✗ {str(e)}")
            print(f"✗ Current path: {self.model_path.absolute()}")
            raise
        except Exception as e:
            print(f"✗ Failed to load model: {str(e)}")
            print(f"✗ Model path: {self.model_path}")
            print(f"✗ Error type: {type(e).__name__}")
            raise
    
    def _load_labels(self):
        """Load label mapping from labels.json in same folder as best.pt"""
        try:
            # labels.json should be in same folder as best.pt
            labels_path = self.model_path.parent / 'labels.json'
            
            if labels_path.exists():
                with open(labels_path, 'r', encoding='utf-8') as f:
                    loaded_labels = json.load(f)
                    
                # Convert string keys to integers
                self.labels = {}
                for key, value in loaded_labels.items():
                    try:
                        self.labels[int(key)] = value
                    except (ValueError, TypeError):
                        self.labels[key] = value
                
                print(f"✓ Labels loaded from: {labels_path.name}")
            else:
                # Default PPE labels for IOCL project
                self.labels = {
                    0: 'helmet',
                    1: 'vest',
                    2: 'gloves',
                    3: 'boots',
                    4: 'no-helmet',
                    5: 'no-vest',
                    6: 'person'
                }
                print(f"⚠ labels.json not found at: {labels_path}")
                print(f"⚠ Using default PPE labels")
            
            print(f"✓ Available classes: {list(self.labels.values())}")
            
        except Exception as e:
            print(f"⚠ Label loading warning: {str(e)}")
            # Fallback to minimal labels
            self.labels = {i: f'class_{i}' for i in range(7)}
    
    def detect(self, frame):
        """
        Run PPE detection on a frame
        
        Args:
            frame: numpy array (BGR image from OpenCV/webcam)
            
        Returns:
            list of detection dicts with keys: class, confidence, bbox, class_id
        """
        if self.model is None:
            print("ERROR: Model not loaded")
            return []
        
        if frame is None or frame.size == 0:
            print("ERROR: Invalid frame received")
            return []
        
        try:
            # Run inference on frame
            results = self.model.predict(
                frame,
                conf=self.conf_threshold,
                device=self.device,
                verbose=False,
                imgsz=640  # Standard YOLO/RT-DETR image size
            )
            
            detections = []
            
            # Parse detection results
            if len(results) > 0:
                result = results[0]
                boxes = result.boxes
                
                if boxes is not None and len(boxes) > 0:
                    for box in boxes:
                        try:
                            # Extract bounding box coordinates
                            xyxy = box.xyxy[0].cpu().numpy()  # [x1, y1, x2, y2]
                            conf = float(box.conf[0].cpu().numpy())
                            cls = int(box.cls[0].cpu().numpy())
                            
                            # Get class name from labels
                            class_name = self.labels.get(cls, f'class_{cls}')
                            
                            detection = {
                                'class': class_name,
                                'confidence': conf,
                                'bbox': {
                                    'x1': int(xyxy[0]),
                                    'y1': int(xyxy[1]),
                                    'x2': int(xyxy[2]),
                                    'y2': int(xyxy[3])
                                },
                                'class_id': cls
                            }
                            
                            detections.append(detection)
                            
                        except Exception as box_error:
                            print(f"Warning: Failed to parse box: {box_error}")
                            continue
            
            return detections
            
        except Exception as e:
            print(f"Detection error: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    def draw_detections(self, frame, detections):
        """
        Draw detection boxes and labels on frame for web display
        
        Args:
            frame: numpy array (BGR image)
            detections: list of detection dicts from detect()
            
        Returns:
            annotated frame with bounding boxes and labels
        """
        if frame is None or frame.size == 0:
            return frame
        
        output = frame.copy()
        
        # PPE color coding (BGR format for OpenCV)
        colors = {
            'helmet': (0, 255, 0),       # Green - Safe
            'vest': (0, 255, 255),        # Yellow - Safe
            'gloves': (255, 0, 255),      # Magenta - Safe
            'boots': (255, 128, 0),       # Orange - Safe
            'no-helmet': (0, 0, 255),     # Red - Violation
            'no-vest': (0, 0, 255),       # Red - Violation
            'person': (255, 255, 255)     # White - Detected person
        }
        
        for det in detections:
            bbox = det['bbox']
            class_name = det['class']
            confidence = det['confidence']
            
            # Get color for this PPE class
            color = colors.get(class_name, (128, 128, 128))
            
            # Draw bounding box
            cv2.rectangle(
                output,
                (bbox['x1'], bbox['y1']),
                (bbox['x2'], bbox['y2']),
                color,
                2
            )
            
            # Create label text
            label = f"{class_name} {confidence:.2f}"
            
            # Get text size for background rectangle
            (text_width, text_height), baseline = cv2.getTextSize(
                label,
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                2
            )
            
            # Draw label background
            cv2.rectangle(
                output,
                (bbox['x1'], bbox['y1'] - text_height - 10),
                (bbox['x1'] + text_width, bbox['y1']),
                color,
                -1
            )
            
            # Draw label text
            cv2.putText(
                output,
                label,
                (bbox['x1'], bbox['y1'] - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 0, 0),  # Black text
                2
            )
        
        return output
    
    def check_ppe_violations(self, detections):
        """
        Check for PPE violations in detections
        
        Args:
            detections: list of detection dicts
            
        Returns:
            dict with violation info for alert system
        """
        violations = {
            'has_violations': False,
            'missing_ppe': [],
            'detected_ppe': [],
            'persons_count': 0
        }
        
        for det in detections:
            class_name = det['class']
            
            # Count persons
            if class_name == 'person':
                violations['persons_count'] += 1
            
            # Check for violations
            if class_name in ['no-helmet', 'no-vest']:
                violations['has_violations'] = True
                violations['missing_ppe'].append(class_name.replace('no-', ''))
            
            # Track detected PPE
            if class_name in ['helmet', 'vest', 'gloves', 'boots']:
                violations['detected_ppe'].append(class_name)
        
        return violations
    
    def get_model_info(self):
        """Get model information for debugging/monitoring"""
        return {
            'model_path': str(self.model_path),
            'model_name': self.model_path.name,
            'device': self.device,
            'confidence_threshold': self.conf_threshold,
            'num_classes': len(self.labels),
            'classes': list(self.labels.values()),
            'cuda_available': torch.cuda.is_available()
        }