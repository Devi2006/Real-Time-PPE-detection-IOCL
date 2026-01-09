import time
from collections import deque
from services.log_service import log_service


class AlertService:
    def __init__(self):
        self.alerts = deque(maxlen=100)
        self.last_alert_time = {}
        self.alert_cooldown = 5  # seconds

    def process_compliance(self, compliance_data, detections):
        now = time.time()

        detected_classes = [
            str(d.get('class', '')).lower()
            for d in detections if isinstance(d, dict)
        ]

        if 'person' not in detected_classes:
            return {
                'alert_triggered': False,
                'message': 'No person detected',
                'timestamp': now
            }

        missing = []
        for m in compliance_data.get('missing_ppe', []):
            if isinstance(m, str):
                missing.append(m.lower())
            elif isinstance(m, dict) and 'type' in m:
                missing.append(m['type'].lower())

        if missing:
            key = ",".join(sorted(missing))
            if key in self.last_alert_time and now - self.last_alert_time[key] < self.alert_cooldown:
                return {'alert_triggered': False, 'timestamp': now}

            message = (
                f"Warning! {missing[0]} not detected."
                if len(missing) == 1
                else f"Warning! {' and '.join(missing)} not detected."
            )

            self.last_alert_time[key] = now
            self.alerts.append({
                'message': message,
                'missing_ppe': missing,
                'severity': 'high',
                'timestamp': now
            })

            from database.db import db
            from datetime import datetime

            db.alerts.insert_one({
                "timestamp": datetime.utcnow(),
                "message": message,
                "missing_ppe": missing,
                "severity": "high"
            })

            log_service.log_warning(message)

            # NEW → Store in DB for PDF history
            try:
                log_service.save_alert(
                    message,
                    {
                        'missing_ppe': missing,
                        'severity': 'high',
                        'timestamp': now
                    }
                        )
            except Exception as e:
                log_service.log_error("DB alert logging failed", e)

            return {
                'alert_triggered': True,
                'message': message,
                'missing_ppe': missing,
                'severity': 'high',
                'timestamp': now
            }

        return {
            'alert_triggered': False,
            'message': 'All safety equipment detected',
            'severity': 'low',
            'timestamp': now
        }

    def get_recent_alerts(self, limit=10):
        return list(self.alerts)[-limit:]

    def get_alert_statistics(self):
        return {
            'total_alerts': len(self.alerts)
        }
    
    def get_latest_alert(self):
        return self.alerts[-1] if self.alerts else None



alert_service = AlertService()
