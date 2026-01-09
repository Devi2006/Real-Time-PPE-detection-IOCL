from flask import Blueprint, jsonify, request, session, send_file
from services.detection_service import detection_service
from services.alert_service import alert_service
from services.log_service import log_service
from services.camera_service import camera
from database.detection_schema import Detection
from datetime import datetime, timedelta
import os

detection_bp = Blueprint('detection', __name__)


@detection_bp.route('/latest_detection', methods=['GET'])
def latest_detection():
    """Get latest detection results from current frame"""
    try:
        if not camera.is_active():
            return jsonify({'error': 'Camera not active'}), 400

        # Get current frame
        frame = camera.get_frame()

        if frame is None:
            return jsonify({'error': 'No frame available'}), 500

        # Process frame
        result = detection_service.process_frame(frame, draw_boxes=False)

        # 🔴 DEBUG: SHOW RAW DETECTIONS
        print("DEBUG DETECTIONS >>>", result['detections'])

        # Check compliance
        compliance = detection_service.check_compliance(result['detections'])

        # Process alerts
        alert_data = alert_service.process_compliance(
            compliance,
            result['detections']
        )

        # 🔥 STEP-2 FORCE VOICE (PROOF ALERT PATH IS REACHED)
        if alert_data.get('alert_triggered'):
            from models.voice_alert import voice_alert_engine
            voice_alert_engine.trigger_custom_alert(
                "Detection route reached alert service"
            )

        # Log detection
        user_id = session.get('user_id', 'anonymous')
        log_service.log_detection(
            user_id=user_id,
            detections=result['detections'],
            compliance_data=compliance,
            save_frame=False
        )

        return jsonify({
            'detections': result['detections'],
            #'count': result['count'],
            'compliance': compliance,
            'alert': alert_data,
            'timestamp': datetime.utcnow().isoformat()
        }), 200

    except Exception as e:
        log_service.log_error("Latest detection error", e)
        return jsonify({'error': str(e)}), 500


@detection_bp.route('/detection_history', methods=['GET'])
def detection_history():
    try:
        limit = request.args.get('limit', 10, type=int)
        user_id = session.get('user_id')

        detections = Detection.get_latest(user_id=user_id, limit=limit)

        for det in detections:
            det['_id'] = str(det['_id'])
            det['timestamp'] = det['timestamp'].isoformat()

        return jsonify({
            'detections': detections,
            'count': len(detections)
        }), 200

    except Exception as e:
        log_service.log_error("Detection history error", e)
        return jsonify({'error': str(e)}), 500


@detection_bp.route('/alert_history', methods=['GET'])
def alert_history():
    try:
        limit = request.args.get('limit', 10, type=int)
        alerts = alert_service.get_recent_alerts(limit=limit)

        for alert in alerts:
            alert['timestamp'] = datetime.fromtimestamp(
                alert['timestamp']
            ).isoformat()

        return jsonify({
            'alerts': alerts,
            'count': len(alerts)
        }), 200

    except Exception as e:
        log_service.log_error("Alert history error", e)
        return jsonify({'error': str(e)}), 500


@detection_bp.route('/statistics', methods=['GET'])
def statistics():
    try:
        user_id = session.get('user_id')

        db_stats = Detection.get_statistics(user_id=user_id)
        alert_stats = alert_service.get_alert_statistics()

        return jsonify({
            'database': db_stats,
            'alerts': alert_stats
        }), 200

    except Exception as e:
        log_service.log_error("Statistics error", e)
        return jsonify({'error': str(e)}), 500


@detection_bp.route('/violations', methods=['GET'])
def violations():
    try:
        days = request.args.get('days', 7, type=int)

        start_date = datetime.utcnow() - timedelta(days=days)
        end_date = datetime.utcnow()

        violations = Detection.get_violations(start_date, end_date)

        for violation in violations:
            violation['_id'] = str(violation['_id'])
            violation['timestamp'] = violation['timestamp'].isoformat()

        return jsonify({
            'violations': violations,
            'count': len(violations),
            'period_days': days
        }), 200

    except Exception as e:
        log_service.log_error("Violations error", e)
        return jsonify({'error': str(e)}), 500


@detection_bp.route('/trigger_alert', methods=['POST'])
def trigger_alert():
    try:
        data = request.get_json()
        message = data.get('message', 'Safety alert')

        alert_data = alert_service.trigger_custom_alert(message)

        return jsonify({
            'message': 'Alert triggered',
            'alert': alert_data
        }), 200

    except Exception as e:
        log_service.log_error("Trigger alert error", e)
        return jsonify({'error': str(e)}), 500


@detection_bp.route('/get_audio/<path:filename>', methods=['GET'])
def get_audio(filename):
    try:
        audio_path = os.path.join('static', 'audio', filename)

        if not os.path.exists(audio_path):
            return jsonify({'error': 'Audio file not found'}), 404

        return send_file(audio_path, mimetype='audio/mpeg')

    except Exception as e:
        log_service.log_error("Get audio error", e)
        return jsonify({'error': str(e)}), 500
    
@detection_bp.route('/snapshot', methods=['GET'])
def snapshot():
    """
    Lightweight snapshot for UI live polling (no inference, no DB logging).
    Returns recent detections + compliance + alerts.
    """
    try:
        snap = detection_service.get_snapshot()

        detections = snap.get('detections', [])
        compliance = snap.get('compliance', {})
        timestamp = snap.get('timestamp', None)

        # recent alert (last 1)
        recent = alert_service.get_recent_alerts(limit=1)

        return jsonify({
            'detections': detections,
            'compliance': compliance,
            'alerts': recent,
            'timestamp': timestamp
        }), 200

    except Exception as e:
        log_service.log_error("Snapshot error", e)
        return jsonify({'error': str(e)}), 500

from flask import send_file
from database.db import db
from services.pdf_service import build_pdf

@detection_bp.route('/alerts/pdf')
def export_alerts_pdf():
    alerts = list(db.alerts.find().sort("timestamp", -1))
    pdf_path = build_pdf(alerts)
    return send_file(pdf_path, as_attachment=True, download_name="ppe_alerts.pdf")
