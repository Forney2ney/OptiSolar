#!/usr/bin/env python3
"""
Solar Panel Monitoring Web Dashboard
Beautiful web interface for monitoring and controlling the solar panel system
"""

from flask import Flask, render_template, Response, jsonify, request, redirect, url_for, session
from flask_socketio import SocketIO, emit
import onnxruntime as ort
import numpy as np
from gpiozero import Servo
from picamera2 import Picamera2
import cv2
import time
from datetime import datetime
from functools import wraps
import threading
import json
import os
from pathlib import Path

app = Flask(__name__)
app.secret_key = os.environ.get("OPTISOLAR_DASHBOARD_SECRET_KEY")
PASSWORD = os.environ.get("OPTISOLAR_DASHBOARD_PASSWORD")
if not app.secret_key or not PASSWORD:
    raise SystemExit("Set OPTISOLAR_DASHBOARD_SECRET_KEY and OPTISOLAR_DASHBOARD_PASSWORD before starting the dashboard.")
socketio = SocketIO(app)

# ==================== CONFIGURATION ====================
STATE_DIR = Path.home() / ".local" / "state" / "optisolar"
MODEL_PATH = str(Path(__file__).resolve().parents[1] / "solar classifire" / "solar_panel_classifier.onnx")
SERVO_PIN = 18
DEFAULT_CHECK_INTERVAL = 300  # 5 minutes
WIPE_CYCLES = 3
LOG_FILE = STATE_DIR / "solar_panel_log.txt"
STATS_FILE = STATE_DIR / "solar_panel_stats.json"
USERNAME = "admin"

# =======================================================

class SolarPanelSystem:
    def __init__(self):
        self.check_interval = DEFAULT_CHECK_INTERVAL
        self.wipe_cycles = WIPE_CYCLES
        self.monitoring_active = False
        self.last_check_time = None
        self.last_status = "Unknown"
        self.last_confidence = 0
        self.monitoring_thread = None
        
        # Load model
        print("Loading model...")
        self.session = ort.InferenceSession(MODEL_PATH, providers=['CPUExecutionProvider'])
        self.input_name = self.session.get_inputs()[0].name
        self.classes = ['clean', 'dusty']
        
        # Initialize camera
        print("Initializing camera...")
        self.picam2 = Picamera2()
        config = self.picam2.create_still_configuration(
            main={"size": (640, 480)},
            lores={"size": (640, 480)},
            display="lores"
        )
        self.picam2.configure(config)
        self.picam2.start()
        time.sleep(2)
        
        # Initialize servo
        print("Initializing servo...")
        self.servo = Servo(SERVO_PIN)
        self.servo.mid()
        
        # Load stats
        self.load_stats()
        
        print("✅ System initialized!")
    
    def load_stats(self):
        """Load statistics from file"""
        if os.path.exists(STATS_FILE):
            with open(STATS_FILE, 'r') as f:
                self.stats = json.load(f)
        else:
            self.stats = {
                'total_checks': 0,
                'total_cleans': 0,
                'clean_count': 0,
                'dusty_count': 0,
                'last_clean': None
            }
    
    def save_stats(self):
        """Save statistics to file"""
        with open(STATS_FILE, 'w') as f:
            json.dump(self.stats, f)
    
    def log(self, message):
        """Log message to file"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_msg = f"[{timestamp}] {message}"
        print(log_msg)
        
        try:
            with open(LOG_FILE, 'a') as f:
                f.write(log_msg + "\n")
        except Exception as e:
            print(f"Warning: Could not write to log: {e}")
        
        # Emit log to web interface
        socketio.emit('new_log', {'message': log_msg})
    
    def get_frame(self):
        """Capture frame for video streaming"""
        try:
            frame = self.picam2.capture_array()
            # Convert RGB to BGR for OpenCV
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            
            # Add status overlay
            status_text = f"Status: {self.last_status}"
            conf_text = f"Confidence: {self.last_confidence:.1%}"
            cv2.putText(frame, status_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(frame, conf_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Encode as JPEG
            ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            return buffer.tobytes()
        except Exception as e:
            print(f"Error capturing frame: {e}")
            return None
    
    def preprocess_image(self, frame):
        """Preprocess image for model"""
        img = cv2.resize(frame, (224, 224))
        img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = img.astype(np.float32) / 255.0
        img = np.transpose(img, (2, 0, 1))
        img = np.expand_dims(img, axis=0)
        return img
    
    def classify(self):
        """Classify panel status"""
        try:
            # Capture frame
            frame = self.picam2.capture_array()
            
            # Preprocess
            img = self.preprocess_image(frame)
            
            # Run inference
            outputs = self.session.run(None, {self.input_name: img})
            predictions = outputs[0][0]
            
            # Get result
            class_idx = np.argmax(predictions)
            confidence = predictions[class_idx]
            pred_class = self.classes[class_idx]
            
            return pred_class, confidence
        except Exception as e:
            self.log(f"❌ Classification error: {e}")
            return None, None
    
    def clean_panel(self):
        """Execute cleaning cycle"""
        self.log(f"🧹 Starting cleaning cycle ({self.wipe_cycles} wipes)...")
        
        try:
            for i in range(self.wipe_cycles):
                self.log(f"   Wipe {i+1}/{self.wipe_cycles}...")
                socketio.emit('cleaning_update', {'wipe': i+1, 'total': self.wipe_cycles})
                self.servo.min()
                time.sleep(0.8)
                self.servo.max()
                time.sleep(0.8)
            
            self.servo.mid()
            time.sleep(0.5)
            
            self.stats['total_cleans'] += 1
            self.stats['last_clean'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.save_stats()
            
            self.log("✅ Cleaning complete!")
            socketio.emit('cleaning_complete', {})
            return True
        except Exception as e:
            self.log(f"❌ Cleaning error: {e}")
            return False
    
    def check_panel(self):
        """Check panel and clean if needed"""
        self.log("📸 Checking panel...")
        socketio.emit('status_update', {'status': 'checking'})
        
        # Classify
        pred_class, confidence = self.classify()
        
        if pred_class is None:
            return
        
        # Update status
        self.last_check_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.last_status = pred_class.upper()
        self.last_confidence = confidence
        
        self.stats['total_checks'] += 1
        if pred_class == 'clean':
            self.stats['clean_count'] += 1
        else:
            self.stats['dusty_count'] += 1
        self.save_stats()
        
        self.log(f"🎯 Result: {pred_class.upper()} ({confidence:.1%})")
        
        # Emit status to web interface
        socketio.emit('status_update', {
            'status': pred_class,
            'confidence': f"{confidence:.1%}",
            'time': self.last_check_time
        })
        
        # Clean if dusty
        if pred_class == 'dusty':
            self.log("⚠️  Panel is DUSTY - Cleaning!")
            self.clean_panel()
        else:
            self.log("✨ Panel is CLEAN")
    
    def monitoring_loop(self):
        """Background monitoring loop"""
        while self.monitoring_active:
            self.check_panel()
            self.log(f"⏳ Next check in {self.check_interval} seconds...")
            time.sleep(self.check_interval)
    
    def start_monitoring(self):
        """Start automatic monitoring"""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.monitoring_thread = threading.Thread(target=self.monitoring_loop, daemon=True)
            self.monitoring_thread.start()
            self.log("▶️  Automatic monitoring started")
            return True
        return False
    
    def stop_monitoring(self):
        """Stop automatic monitoring"""
        if self.monitoring_active:
            self.monitoring_active = False
            self.log("⏸️  Automatic monitoring stopped")
            return True
        return False
    
    def get_logs(self, lines=50):
        """Get recent log entries"""
        try:
            with open(LOG_FILE, 'r') as f:
                all_lines = f.readlines()
                return all_lines[-lines:]
        except:
            return []

# Initialize system
STATE_DIR.mkdir(parents=True, exist_ok=True)
system = SolarPanelSystem()

# Authentication decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == USERNAME and password == PASSWORD:
            session['logged_in'] = True
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error="Invalid credentials")
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    return render_template('index.html')

@app.route('/logs')
@login_required
def logs():
    return render_template('logs.html')

@app.route('/settings')
@login_required
def settings():
    return render_template('settings.html')

# Video feed
def generate_frames():
    while True:
        frame = system.get_frame()
        if frame:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        time.sleep(0.1)

@app.route('/video_feed')
@login_required
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

# API endpoints
@app.route('/api/status')
@login_required
def api_status():
    return jsonify({
        'monitoring_active': system.monitoring_active,
        'last_status': system.last_status,
        'last_confidence': f"{system.last_confidence:.1%}",
        'last_check': system.last_check_time,
        'check_interval': system.check_interval,
        'wipe_cycles': system.wipe_cycles,
        'stats': system.stats
    })

@app.route('/api/clean', methods=['POST'])
@login_required
def api_clean():
    system.log("🖱️  Manual clean triggered from web interface")
    system.clean_panel()
    return jsonify({'success': True})

@app.route('/api/check', methods=['POST'])
@login_required
def api_check():
    system.log("🖱️  Manual check triggered from web interface")
    system.check_panel()
    return jsonify({'success': True})

@app.route('/api/start_monitoring', methods=['POST'])
@login_required
def api_start_monitoring():
    success = system.start_monitoring()
    return jsonify({'success': success})

@app.route('/api/stop_monitoring', methods=['POST'])
@login_required
def api_stop_monitoring():
    success = system.stop_monitoring()
    return jsonify({'success': success})

@app.route('/api/settings', methods=['POST'])
@login_required
def api_settings():
    data = request.json
    if 'check_interval' in data:
        system.check_interval = int(data['check_interval'])
    if 'wipe_cycles' in data:
        system.wipe_cycles = int(data['wipe_cycles'])
    system.log(f"⚙️  Settings updated: Interval={system.check_interval}s, Wipes={system.wipe_cycles}")
    return jsonify({'success': True})

@app.route('/api/logs')
@login_required
def api_logs():
    logs = system.get_logs(100)
    return jsonify({'logs': logs})

if __name__ == '__main__':
    print("=" * 70)
    print("🌞 Solar Panel Web Dashboard Starting...")
    print("=" * 70)
    print(f"\n📱 Access dashboard at: http://127.0.0.1:5000")
    print(f"👤 Username: {USERNAME}")
    print("=" * 70)
    
    socketio.run(app, host='127.0.0.1', port=5000, debug=False)
