from flask import Blueprint, Response, jsonify, request
from services.camera_service import camera
from services.detection_service import detection_service
from services.log_service import log_service
import time

camera_bp = Blueprint('camera', __name__)

@camera_bp.route('/start', methods=['POST'])
def start_camera():
    """Start camera capture"""
    try:
        if camera.start():
            log_service.log_info("Camera started")
            return jsonify({'message': 'Camera started', 'status': 'running'}), 200
        else:
            return jsonify({'error': 'Failed to start camera'}), 500
    except Exception as e:
        log_service.log_error("Camera start error", e)
        return jsonify({'error': str(e)}), 500

@camera_bp.route('/stop', methods=['POST'])
def stop_camera():
    """Stop camera capture"""
    try:
        camera.stop()
        log_service.log_info("Camera stopped")
        return jsonify({'message': 'Camera stopped', 'status': 'stopped'}), 200
    except Exception as e:
        log_service.log_error("Camera stop error", e)
        return jsonify({'error': str(e)}), 500

@camera_bp.route('/status', methods=['GET'])
def camera_status():
    """Get camera status"""
    return jsonify({
        'is_active': camera.is_active(),
        'fps': camera.get_fps()
    }), 200

@camera_bp.route('/video_feed')
def video_feed():
    """Video streaming route with PPE detection"""
    def generate():
        """Generate video frames with detection"""
        while True:
            try:
                if not camera.is_active():
                    time.sleep(0.1)
                    continue
                
                # Get frame from camera
                frame = camera.get_frame()
                
                if frame is None:
                    time.sleep(0.1)
                    continue
                
                # Process frame with detection
                result = detection_service.process_frame(frame, draw_boxes=True)
                
                # Get annotated frame
                output_frame = result.get('frame', frame)
                
                # Encode to JPEG
                jpeg_bytes = detection_service.encode_frame_to_jpeg(output_frame)
                
                # Yield frame in multipart format
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + jpeg_bytes + b'\r\n')
                
                # Small delay to control frame rate
                time.sleep(0.03)  # ~30 FPS
                
            except GeneratorExit:
                break
            except Exception as e:
                log_service.log_error("Video feed error", e)
                time.sleep(0.1)
    
    return Response(generate(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@camera_bp.route('/snapshot', methods=['GET'])
def snapshot():
    """Get a single snapshot from camera"""
    try:
        if not camera.is_active():
            return jsonify({'error': 'Camera not active'}), 400
        
        frame = camera.get_frame()
        
        if frame is None:
            return jsonify({'error': 'No frame available'}), 500
        
        # Process with detection
        result = detection_service.process_frame(frame, draw_boxes=True)
        
        # Encode to base64
        base64_frame = detection_service.encode_frame_to_base64(result['frame'])
        
        return jsonify({
            'image': base64_frame,
            'detections': result['detections'],
            'count': result['count']
        }), 200
        
    except Exception as e:
        log_service.log_error("Snapshot error", e)
        return jsonify({'error': str(e)}), 500