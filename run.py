#!/usr/bin/env python3
"""
IOCL PPE Detection System - Entry Point
Run this file to start the application
"""

import sys
import os

# CRITICAL: Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from services.log_service import log_service
from services.camera_service import camera
import signal

def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    print("\n\n🛑 Shutting down gracefully...")
    
    # Stop camera
    if camera.is_active():
        camera.stop()
    
    log_service.log_info("Application shutdown")
    sys.exit(0)

def main():
    """Main entry point"""
    
    # Register signal handler
    signal.signal(signal.SIGINT, signal_handler)
    
    # ASCII Art Banner
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║          IOCL PPE DETECTION SYSTEM                        ║
    ║          Real-time Safety Monitoring                      ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    try:
        # Create Flask app
        app = create_app()

        print("\n=== ROUTES ===")
        for rule in app.url_map.iter_rules():
            print(rule)
        print("==============\n")

        
        # Get configuration
        host = os.getenv('FLASK_HOST', '0.0.0.0')
        port = int(os.getenv('FLASK_PORT', 5001))
        debug = os.getenv('FLASK_ENV', 'development') == 'development'
        
        log_service.log_info(f"Starting server on {host}:{port}")
        
        print(f"""
    ✓ Server starting...
    ✓ Access the application at: http://localhost:{port}
    ✓ Press Ctrl+C to stop
        """)
        
        # Run the app
        app.run(
            host=host,
            port=port,
            debug=False, 
            threaded=True
        )
        
    except Exception as e:
        log_service.log_error("Failed to start application", e)
        print(f"\n✗ Error: {str(e)}")
        sys.exit(1)

if __name__ == '__main__':
    main()