from flask import Blueprint
from .auth_routes import auth_bp
#from .admin_routes import admin_bp
from .camera_routes import camera_bp
from .detection_routes import detection_bp
from .page_routes import page_bp

def register_blueprints(app):
    """Register all blueprints with the Flask app"""
    
    # Authentication routes
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    
    # Admin routes
    #app.register_blueprint(admin_bp, url_prefix='/api/admin')
    
    # Camera routes
    app.register_blueprint(camera_bp, url_prefix='/api/camera')
    
    # Detection routes
    app.register_blueprint(detection_bp, url_prefix='/api/detection')
    
    # Page routes (no prefix as they serve HTML pages)
    app.register_blueprint(page_bp)
    

    print("✓ All blueprints registered successfully")
    print("  - Auth routes: /api/auth/*")
    print("  - Admin routes: /api/admin/*")
    print("  - Camera routes: /api/camera/*")
    print("  - Detection routes: /api/detection/*")
    print("  - Page routes: /*")