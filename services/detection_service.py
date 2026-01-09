"""
PPE Detection Service
Handles real-time PPE detection, compliance checking, and frame processing
"""

import cv2
import base64
from datetime import datetime
from pathlib import Path

try:
    from models.rt_detr.inference import PPEDetector
    from services.log_service import log_service
    from config import Config
except ImportError as e:
    print(f"Import error in detection_service: {e}")
    raise


class DetectionService:
    """PPE Detection Service using RT-DETR"""

    def __init__(self):
        self.detector = None
        self.is_initialized = False
        self.last_detections = []
        self.detection_count = 0
        self.snapshot = {
            'detections': [],
            'compliance': {},
            'timestamp': None
        }


        try:
            model_path = getattr(Config, 'MODEL_PATH', None)
            if model_path is None:
                model_path = Path('models/rt_detr/best.pt')
                log_service.log_warning(
                    "MODEL_PATH not in config, using default: models/rt_detr/best.pt"
                )

            conf_threshold = getattr(Config, 'MODEL_CONFIDENCE', 0.5)

            self.detector = PPEDetector(
                model_path=str(model_path),
                device='auto',
                conf_threshold=conf_threshold
            )

            self.is_initialized = True

            log_service.log_info("✓ Detection service initialized successfully")
            log_service.log_info(f"✓ Model path: {model_path}")
            log_service.log_info(f"✓ Confidence threshold: {conf_threshold}")
            log_service.log_info(f"✓ Device: {self.detector.device}")

        except Exception as e:
            log_service.log_error("Failed to initialize detection service", e)
            self.detector = None
            self.is_initialized = False

    def process_frame(self, frame, draw_boxes=True):
        """Process frame with PPE detection"""

        if not self.is_initialized or self.detector is None:
            return {
                'success': False,
                'detections': [],
                'frame': frame,
                'count': 0,
                'error': 'Detector not initialized',
                'timestamp': datetime.now().isoformat()
            }

        if frame is None or frame.size == 0:
            return {
                'success': False,
                'detections': [],
                'frame': None,
                'count': 0,
                'error': 'Invalid frame',
                'timestamp': datetime.now().isoformat()
            }

        try:
            # 🔍 Run detection
            raw_detections = self.detector.detect(frame)
            self.detection_count += 1

            # 🔥 NORMALIZE LABELS (CRITICAL FIX)
            detections = []
            for det in raw_detections:
                d = det.copy()

                if 'class' in d and isinstance(d['class'], str):
                    d['class'] = d['class'].lower()

                if 'label' in d and isinstance(d['label'], str):
                    d['label'] = d['label'].lower()

                detections.append(d)

            self.last_detections = detections

            # Draw boxes
            output_frame = (
                self.detector.draw_detections(frame, detections)
                if draw_boxes and detections
                else frame.copy()
            )

            self._add_frame_info(output_frame, len(detections))

            return {
                'success': True,
                'detections': detections,
                'frame': output_frame,
                'count': len(detections),
                'timestamp': datetime.now().isoformat(),
                'frame_number': self.detection_count
            }

        except Exception as e:
            log_service.log_error("Frame processing error", e)
            return {
                'success': False,
                'detections': [],
                'frame': frame,
                'count': 0,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def _add_frame_info(self, frame, detection_count):
        """Overlay timestamp and detection count"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cv2.putText(frame, f"Time: {timestamp}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        cv2.putText(frame, f"Detections: {detection_count}", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

    def check_compliance(self, detections):
        """Check PPE compliance"""

        required_ppe = ['helmet', 'vest', 'gloves', 'boots']
        detected_classes = [d['class'] for d in detections]

        has_person = 'person' in detected_classes

        violations = []
        for d in detections:
            if 'no-' in d['class']:
                violations.append({
                    'type': d['class'].replace('no-', ''),
                    'severity': 'high',
                    'confidence': d.get('confidence', 0),
                    'bbox': d.get('bbox')
                })

        detected_ppe = [c for c in detected_classes if c in required_ppe]
        missing_ppe = []

        if has_person:
            for ppe in required_ppe:
                if ppe not in detected_ppe:
                    missing_ppe.append(ppe)

        is_compliant = has_person and not violations and not missing_ppe

        compliance_score = (
            (len(detected_ppe) / len(required_ppe)) * 100
            if has_person else 0
        )

        return {
            'is_compliant': is_compliant,
            'has_person': has_person,
            'detected_ppe': detected_ppe,
            'missing_ppe': missing_ppe,
            'violations': violations,
            'compliance_score': round(compliance_score, 2),
            'timestamp': datetime.now().isoformat()
        }

    def encode_frame_to_jpeg(self, frame, quality=85):
        """Encode frame to JPEG"""
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        success, buffer = cv2.imencode('.jpg', frame, encode_param)
        return buffer.tobytes() if success else b''

    def encode_frame_to_base64(self, frame, quality=85):
        jpeg_bytes = self.encode_frame_to_jpeg(frame, quality)
        return base64.b64encode(jpeg_bytes).decode('utf-8') if jpeg_bytes else ''

    def get_last_detections(self):
        return {
            'detections': self.last_detections,
            'count': len(self.last_detections),
            'timestamp': datetime.now().isoformat()
        }

    def update_snapshot(self, detections, compliance):
        self.snapshot['detections'] = detections
        self.snapshot['compliance'] = compliance
        self.snapshot['timestamp'] = datetime.now().isoformat()

    def get_snapshot(self):
        return self.snapshot


# 🔥 Global instance
detection_service = DetectionService()
