import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), 'instance', 'config.env'))
from pathlib import Path



class Config:
    """Application configuration class"""
    MODEL_PATH = Path('models/rt_detr/best.pt')
    MODEL_CONFIDENCE = 0.5  # Confidence threshold
    
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'True') == 'True'

    # Safari / Cookie compatibility
    SESSION_COOKIE_SAMESITE = 'None'     # Safari-friendly for fetch → redirect
    SESSION_COOKIE_SECURE = False        # Keep False for localhost (HTTPS not used)
    SESSION_COOKIE_HTTPONLY = False      # Allows JS to read/write session if needed
    
    # MongoDB
    MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
    DB_NAME = os.getenv('DB_NAME', 'iocl_ppe_detection')
    
    # Model - Try both model.pt and best.pt
    MODEL_DIR = os.path.join(os.path.dirname(__file__), 'models', 'rt_detr')
    
    
    # Fallback to best.pt if model.pt doesn't exist
    if not os.path.exists(MODEL_PATH):
        BEST_PT = os.path.join(MODEL_DIR, 'best.pt')
        if os.path.exists(BEST_PT):
            MODEL_PATH = BEST_PT
    
    LABELS_PATH = os.path.join(MODEL_DIR, 'labels.json')
    MODEL_CONFIDENCE = float(os.getenv('MODEL_CONFIDENCE', '0.5'))
    FRAME_SKIP = int(os.getenv('FRAME_SKIP', '2'))
    
    # Alert
    ALERT_COOLDOWN = int(os.getenv('ALERT_COOLDOWN', '5'))
    VOICE_ALERTS_ENABLED = os.getenv('VOICE_ALERTS_ENABLED', 'True') == 'True'
    
    # Paths
    TEMPLATE_FOLDER = os.path.join(os.path.dirname(__file__), 'templates')
    LOG_FOLDER = os.path.join(os.path.dirname(__file__), 'logs')
    
    # Camera
    CAMERA_ID = int(os.getenv('CAMERA_ID', '0'))
    CAMERA_WIDTH = int(os.getenv('CAMERA_WIDTH', '1280'))
    CAMERA_HEIGHT = int(os.getenv('CAMERA_HEIGHT', '720'))
    CAMERA_FPS = int(os.getenv('CAMERA_FPS', '30'))