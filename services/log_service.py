import logging
import os
from datetime import datetime
from database.detection_schema import Detection
from config import Config


class LogService:
    """Service for logging system events and detections"""
    
    def __init__(self):
        self._setup_logging()
    
    def _setup_logging(self):
        """Setup file and console logging"""
        # Create logs directory if it doesn't exist
        os.makedirs(Config.LOG_FOLDER, exist_ok=True)
        
        log_file = os.path.join(Config.LOG_FOLDER, 'system.log')
        
        # Configure logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        
        self.logger = logging.getLogger('IOCL_PPE')
    
    def log_detection(self, user_id, detections, compliance_data, save_frame=False, frame_data=None):
        """
        Log detection event to database
        
        Args:
            user_id: User or session ID
            detections: List of detection dicts
            compliance_data: Compliance check results
            save_frame: Whether to save frame data
            frame_data: Base64 encoded frame
        
        Returns:
            ObjectId: Inserted detection ID
        """
        try:
            frame_to_save = frame_data if save_frame else None
            
            detection_id = Detection.create(
                user_id=user_id,
                detections=detections,
                frame_data=frame_to_save,
                is_compliant=compliance_data['is_compliant'],
                missing_ppe=compliance_data['missing_ppe']
            )
            
            if detection_id:
                self.logger.info(
                    f"Detection logged: User={user_id}, "
                    f"Count={len(detections)}, "
                    f"Compliant={compliance_data['is_compliant']}"
                )
            
            return detection_id
            
        except Exception as e:
            self.logger.error(f"Failed to log detection: {str(e)}")
            return None
    
    def log_info(self, message):
        """Log info message"""
        self.logger.info(message)
    
    def log_warning(self, message):
        """Log warning message"""
        self.logger.warning(message)
    
    def log_error(self, message, exception=None):
        """Log error message"""
        if exception:
            self.logger.error(f"{message}: {str(exception)}", exc_info=True)
        else:
            self.logger.error(message)
    
    def log_user_action(self, user_id, action, details=None):
        """Log user action"""
        message = f"User {user_id} - {action}"
        if details:
            message += f" - {details}"
        self.logger.info(message)

    def save_alert(self, message, details):
        """Temporarily disable DB alert logging to keep system stable"""
        self.logger.info(f"[ALERT] {message} | Details={details}")



# Global log service instance
log_service = LogService()