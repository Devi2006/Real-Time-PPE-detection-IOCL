from flask import Flask, session, render_template
from flask_cors import CORS
from config import Config
from routes import register_blueprints
from services.log_service import log_service
import os

def create_app():
    """Application factory pattern"""
    
    # Initialize Flask app
    app = Flask(__name__, 
                template_folder='templates',
                static_folder='static')
    
    # Load configuration
    app.config.from_object(Config)
    
    # Enable CORS
    CORS(app, supports_credentials=True)
    
    # Configure session
    app.secret_key = Config.SECRET_KEY
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['SESSION_TYPE'] = 'filesystem'
    
    # Ensure required directories exist
    os.makedirs(Config.LOG_FOLDER, exist_ok=True)
    os.makedirs(os.path.join(app.root_path, 'instance'), exist_ok=True)
    #os.makedirs(os.path.join(app.root_path, 'templates'), exist_ok=True)
    #os.makedirs(os.path.join(app.root_path, 'static'), exist_ok=True)
    
    # Register all blueprints
    register_blueprints(app)
    
    # --- FORCE HTML ROUTES FOR LOGIN PAGE ---
    @app.route('/auth')
    @app.route('/auth.html')
    def force_auth_page():
        return render_template('auth.html', username=None, role=None, user_id=None)

    # Error handlers
    #@app.errorhandler(404)
    #def not_found(error):
        #return {'error': 'Not found'}, 404
    
    @app.errorhandler(500)
    def internal_error(error):
        log_service.log_error("Internal server error", error)
        return {'error': 'Internal server error'}, 500
    
    # Health check endpoint
    @app.route('/health')
    def health_check():
        return {'status': 'healthy', 'message': 'IOCL PPE Detection System'}, 200
    
    log_service.log_info("Flask application created successfully")
    
    return app

# Create app instance
app = create_app()

from services.detection_service import detection_service
from services.alert_service import alert_service
from services.camera_service import camera
import threading, time

def inference_loop():
    while True:
        if camera.is_active():
            frame = camera.get_frame()
            if frame is not None:
                result = detection_service.process_frame(frame, draw_boxes=False)
                compliance = detection_service.check_compliance(result['detections'])
                alert_service.process_compliance(compliance, result['detections'])
                detection_service.update_snapshot(result['detections'], compliance)
        time.sleep(0.2)  # 5 FPS approx

# start inference worker
threading.Thread(target=inference_loop, daemon=True).start()

