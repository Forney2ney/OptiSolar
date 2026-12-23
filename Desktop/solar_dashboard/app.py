#!/usr/bin/env python3
from flask import Flask, render_template, Response, jsonify, request, redirect, url_for, session
from picamera2 import Picamera2
from gpiozero import Servo
from gpiozero.pins.pigpio import PiGPIOFactory
import onnxruntime as ort
import numpy as np
import cv2
import threading
import time
from datetime import datetime
from functools import wraps
import json
import os

app = Flask(__name__)
app.secret_key = os.environ.get("OPTISOLAR_DASHBOARD_SECRET_KEY")
PASSWORD = os.environ.get("OPTISOLAR_DASHBOARD_PASSWORD")
if not app.secret_key or not PASSWORD:
    raise SystemExit("Set OPTISOLAR_DASHBOARD_SECRET_KEY and OPTISOLAR_DASHBOARD_PASSWORD before starting the dashboard.")

MODEL_PATH = "/home/pi/solar classifire/solar_panel_classifier.onnx"
SERVO_PIN = 18
LOG_FILE = "/home/pi/solar_panel_log.txt"
STATS_FILE = "/home/pi/solar_panel_stats.json"


monitoring_active = False
check_interval = 300
wipe_cycles = 3

status = {
    'classification': 'Unknown',
    'confidence': 0,
    'last_check': 'Never',
    'is_cleaning': False,
    'total_checks': 0,
    'total_cleans': 0
}

picam2 = None
servo = None
session_ort = None
input_name = None

def init():
    global picam2, servo, session_ort, input_name
    try:
        print("Initializing camera...")
        picam2 = Picamera2()
        config = picam2.create_video_configuration(main={"size": (640, 480)})
        picam2.configure(config)
        picam2.start()
        time.sleep(2)
        print("✅ Camera ready")
        
        print("Initializing servo with pigpio...")
        factory = PiGPIOFactory()
        servo = Servo(SERVO_PIN, pin_factory=factory)
        servo.mid()
        print("✅ Servo ready")
        
        print("Loading model...")
        session_ort = ort.InferenceSession(MODEL_PATH, providers=['CPUExecutionProvider'])
        input_name = session_ort.get_inputs()[0].name
        print("✅ Model ready")
        
        return True
    except Exception as e:
        print(f"❌ Init error: {e}")
        import traceback
        traceback.print_exc()
        return False

def load_stats():
    if os.path.exists(STATS_FILE):
        with open(STATS_FILE) as f:
            return json.load(f)
    return {'total_checks': 0, 'total_cleans': 0}

def save_stats(s):
    with open(STATS_FILE, 'w') as f:
        json.dump(s, f)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def gen_frames():
    while True:
        if not picam2:
            time.sleep(0.1)
            continue
        try:
            frame = picam2.capture_array()
            
            # Convert RGBA to RGB if needed
            if frame.shape[2] == 4:
                frame = cv2.cvtColor(frame, cv2.COLOR_RGBA2RGB)
            
            # Convert RGB to BGR for OpenCV
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            
            text = f"{status['classification']} ({status['confidence']:.1f}%)"
            color = (0, 255, 0) if status['classification'] == 'CLEAN' else (0, 0, 255)
            cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            
            _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        except:
            time.sleep(0.1)

def classify():
    try:
        if not picam2:
            return None, None
        
        frame = picam2.capture_array()
        
        # Convert RGBA to RGB if needed
        if frame.shape[2] == 4:
            frame = cv2.cvtColor(frame, cv2.COLOR_RGBA2RGB)
        
        # Resize and normalize
        img = cv2.resize(frame, (224, 224))
        img = img.astype(np.float32) / 255.0
        img = np.transpose(img, (2, 0, 1))
        img = np.expand_dims(img, 0)
        
        if not session_ort:
            return None, None
        
        # Run inference
        out = session_ort.run(None, {input_name: img})
        pred = out[0][0]
        
        idx = np.argmax(pred)
        conf = float(pred[idx])
        cls = ['clean', 'dusty'][idx]
        
        return cls, conf
        
    except Exception as e:
        print(f"❌ Classification error: {e}")
        return None, None

def clean():
    global status
    status['is_cleaning'] = True
    try:
        log("🧹 Cleaning started")
        
        # Start at center
        servo.mid()
        time.sleep(0.5)
        
        for i in range(wipe_cycles):
            log(f"   Wipe {i+1}/{wipe_cycles}")
            
            # Move RIGHT (max position)
            servo.max()
            time.sleep(1.0)
            
            time.sleep(0.2)
            
            # Move DOWN/LEFT (min position)
            servo.min()
            time.sleep(1.0)
            
            time.sleep(0.2)
        
        # Return to center
        servo.mid()
        time.sleep(0.5)
        
        s = load_stats()
        s['total_cleans'] = s.get('total_cleans', 0) + 1
        save_stats(s)
        status['total_cleans'] = s['total_cleans']
        log("✅ Cleaning complete")
        return True
    except Exception as e:
        log(f"❌ Clean error: {e}")
        return False
    finally:
        status['is_cleaning'] = False

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(LOG_FILE, 'a') as f:
            f.write(f"[{ts}] {msg}\n")
        print(f"[{ts}] {msg}")
    except:
        pass

def monitor_loop():
    global monitoring_active, status
    log("🚀 Monitoring started")
    
    while monitoring_active:
        try:
            log("⏰ Running check...")
            
            cls, conf = classify()
            
            if cls:
                log(f"✅ Result: {cls.upper()} ({conf*100:.1f}%)")
                
                status['classification'] = cls.upper()
                status['confidence'] = conf * 100
                status['last_check'] = datetime.now().strftime("%H:%M:%S")
                
                s = load_stats()
                s['total_checks'] = s.get('total_checks', 0) + 1
                save_stats(s)
                status['total_checks'] = s['total_checks']
                
                if cls == 'dusty':
                    log("⚠️ Panel is DUSTY - Auto-cleaning!")
                    clean()
            else:
                log("❌ Classification failed")
            
            log(f"😴 Sleeping for {check_interval} seconds...")
            time.sleep(check_interval)
            
        except Exception as e:
            log(f"❌ Monitor error: {e}")
            time.sleep(10)
    
    log("⏹️ Monitoring stopped")

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form.get('password') == PASSWORD:
            session['logged_in'] = True
            return redirect(url_for('index'))
        return render_template('login.html', error='Invalid password')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    return render_template('index.html', 
                         status=status,
                         monitoring_active=monitoring_active,
                         check_interval=check_interval,
                         wipe_cycles=wipe_cycles)

@app.route('/video_feed')
@login_required
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/status')
@login_required
def api_status():
    return jsonify({
        'status': status,
        'monitoring_active': monitoring_active,
        'check_interval': check_interval,
        'wipe_cycles': wipe_cycles
    })

@app.route('/api/clean', methods=['POST'])
@login_required
def api_clean():
    threading.Thread(target=clean).start()
    return jsonify({'success': True})

@app.route('/api/monitoring/<action>', methods=['POST'])
@login_required
def api_monitoring(action):
    global monitoring_active
    if action == 'start':
        if not monitoring_active:
            monitoring_active = True
            threading.Thread(target=monitor_loop, daemon=True).start()
            log("▶️ Monitoring enabled")
        return jsonify({'success': True})
    elif action == 'stop':
        monitoring_active = False
        log("⏸️ Monitoring disabled")
        return jsonify({'success': True})

@app.route('/api/settings', methods=['POST'])
@login_required
def api_settings():
    global check_interval, wipe_cycles
    data = request.json
    if 'check_interval' in data:
        check_interval = int(data['check_interval'])
    if 'wipe_cycles' in data:
        wipe_cycles = int(data['wipe_cycles'])
    log(f"⚙️ Settings updated: {check_interval}s interval, {wipe_cycles} wipes")
    return jsonify({'success': True})

@app.route('/api/logs')
@login_required
def api_logs():
    try:
        with open(LOG_FILE) as f:
            lines = f.readlines()
        return jsonify({'logs': lines[-50:]})
    except:
        return jsonify({'logs': []})

if __name__ == '__main__':
    print("=" * 70)
    print("Solar Panel Monitoring Dashboard")
    print("=" * 70)
    
    if not init():
        print("\n❌ Failed to initialize. Check errors above.")
        exit(1)
    
    s = load_stats()
    status['total_checks'] = s.get('total_checks', 0)
    status['total_cleans'] = s.get('total_cleans', 0)
    
    print(f"\n🌐 Access at: http://127.0.0.1:5000")
    print("\n✅ Dashboard ready!\n")
    
    app.run(host='127.0.0.1', port=5000, debug=False, threaded=True)
