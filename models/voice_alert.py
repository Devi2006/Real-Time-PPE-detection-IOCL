"""
Voice Alert Engine for PPE Violations
Uses pyttsx3 for text-to-speech alerts
"""

import pyttsx3
import threading
import time
from queue import Queue


class VoiceAlertEngine:
    """Voice alert system for PPE compliance violations"""

    def __init__(self):
        self.engine = None
        self.alert_queue = Queue()
        self.last_alert_time = {}
        self.cooldown = 5  # seconds
        self._running = True

        self._initialize_engine()
        self._start_worker()   # 🔥 AUTO START WORKER

    def _initialize_engine(self):
        """Initialize pyttsx3 engine once"""
        try:
            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", 150)
            self.engine.setProperty("volume", 0.9)

            voices = self.engine.getProperty("voices")
            if voices:
                self.engine.setProperty("voice", voices[0].id)

            print("✓ Voice alert engine initialized")

        except Exception as e:
            print(f"⚠ Voice engine initialization failed: {e}")
            self.engine = None

    def _start_worker(self):
        """Start background voice worker thread"""
        if not self.engine:
            return

        threading.Thread(
            target=self._process_alerts,
            daemon=True
        ).start()

        print("✓ Voice alert worker started")

    def _process_alerts(self):
        """Background thread that speaks queued alerts"""
        while self._running:
            try:
                message = self.alert_queue.get()
                if message:
                    self.engine.say(message)
                    self.engine.runAndWait()
                self.alert_queue.task_done()
            except Exception as e:
                print(f"Voice alert error: {e}")
                time.sleep(0.5)

    def trigger_alert(self, missing_ppe):
        """
        Trigger a voice alert for missing PPE

        Args:
            missing_ppe (list): List of missing PPE items
        """
        if not self.engine or not missing_ppe:
            return

        alert_key = ",".join(sorted(missing_ppe))
        now = time.time()

        if alert_key in self.last_alert_time:
            if now - self.last_alert_time[alert_key] < self.cooldown:
                return

        # Build alert message
        if len(missing_ppe) == 1:
            message = f"Warning! {missing_ppe[0]} not detected. Please wear required PPE."
        else:
            items = " and ".join(missing_ppe)
            message = f"Warning! {items} not detected. Please wear all required PPE."

        self.alert_queue.put(message)
        self.last_alert_time[alert_key] = now

        print(f"🔊 Voice Alert Queued: {message}")

    def trigger_custom_alert(self, message):
        """Trigger a custom voice alert"""
        if self.engine and message:
            self.alert_queue.put(message)
            print(f"🔊 Custom Voice Alert: {message}")

    def test_voice(self):
        """Test voice output"""
        if self.engine:
            self.alert_queue.put(
                "Voice alert system initialized successfully."
            )
            return True
        return False


# 🔥 SINGLE GLOBAL INSTANCE (IMPORTANT)
voice_alert_engine = VoiceAlertEngine()
