import cv2
import threading
import time
from services.log_service import log_service

class CameraService:
    """Service for camera capture"""
    
    def __init__(self):
        self.cap = None
        self.frame = None
        self.is_running = False
        self.lock = threading.Lock()
        self.thread = None
        self.fps = 0
        self.frame_count = 0
        self.last_fps_check = time.time()
    
    def start(self, camera_id=0):
        """Start camera capture"""
        try:
            if self.is_running:
                log_service.log_warning("Camera already running")
                return True
            
            self.cap = cv2.VideoCapture(camera_id)
            
            if not self.cap.isOpened():
                log_service.log_error("Failed to open camera")
                return False
            
            # Set camera properties
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            
            self.is_running = True
            self.thread = threading.Thread(target=self._capture_loop, daemon=True)
            self.thread.start()
            
            log_service.log_info("Camera started successfully")
            return True
            
        except Exception as e:
            log_service.log_error("Camera start failed", e)
            return False
    
    def _capture_loop(self):
        """Background thread for capturing frames"""
        while self.is_running:
            ret, frame = self.cap.read()
            
            if ret:
                with self.lock:
                    self.frame = frame
                    self.frame_count += 1
                
                # Calculate FPS
                current_time = time.time()
                if current_time - self.last_fps_check >= 1.0:
                    self.fps = self.frame_count
                    self.frame_count = 0
                    self.last_fps_check = current_time
            else:
                log_service.log_warning("Failed to read frame from camera")
                time.sleep(0.1)
    
    def get_frame(self):
        """Get latest frame"""
        with self.lock:
            return self.frame.copy() if self.frame is not None else None
    
    def stop(self):
        """Stop camera capture"""
        self.is_running = False
        
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2)
        
        if self.cap:
            self.cap.release()
            self.cap = None
        
        log_service.log_info("Camera stopped")
    
    def is_active(self):
        """Check if camera is active"""
        return self.is_running and self.cap is not None
    
    def get_fps(self):
        """Get current FPS"""
        return self.fps

# Global camera instance
camera = CameraService()