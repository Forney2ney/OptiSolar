# Solar Panel Dust Detection System - Setup Guide

## 📁 Files Overview

1. **1_test_camera.py** - Test USB camera
2. **2_test_model.py** - Test classification model
3. **3_test_servo.py** - Test servo motor
4. **solar_panel_monitor.py** - Main monitoring system

---

## 🚀 Setup Instructions

### Step 1: Install Dependencies

```bash
# Install required packages
pip install ultralytics opencv-python --break-system-packages
```

### Step 2: Copy Files to Raspberry Pi

Copy all these files to your Pi:
```
/home/pi/solar_panel_scripts/
```

### Step 3: Make Scripts Executable

```bash
cd /home/pi/solar_panel_scripts/
chmod +x *.py
```

---

## 🧪 Testing (Run in Order)

### Test 1: Camera
```bash
python3 1_test_camera.py
```
**Expected:** Camera opens, captures image, saves to `/home/pi/camera_test.jpg`

### Test 2: Model
```bash
python3 2_test_model.py
```
**Expected:** Model loads, classifies image as "clean" or "dusty"

### Test 3: Servo
```bash
python3 3_test_servo.py
```
**Expected:** Servo moves through full range, performs cleaning motion

---

## ▶️ Running the Main System

### Run Once (Test Mode)
```bash
python3 solar_panel_monitor.py --once
```
This will:
- Capture one image
- Classify it
- Clean if dusty
- Exit

### Run Continuously (Normal Operation)
```bash
python3 solar_panel_monitor.py
```
This will:
- Check panel every 5 minutes
- Clean if dusty
- Log all actions
- Run until you press Ctrl+C

### Custom Check Interval
```bash
# Check every 10 minutes (600 seconds)
python3 solar_panel_monitor.py --interval 600

# Check every hour (3600 seconds)
python3 solar_panel_monitor.py --interval 3600
```

---

## ⚙️ Configuration

Edit `solar_panel_monitor.py` to change settings:

```python
MODEL_PATH = "/home/pi/solar classifire/solar_panel_classifier.pt"
SERVO_PIN = 18           # GPIO pin for servo
CHECK_INTERVAL = 300     # Seconds between checks (5 minutes)
WIPE_CYCLES = 3          # Number of back-and-forth wipes
LOG_FILE = "/home/pi/solar_panel_log.txt"
```

---

## 📝 Viewing Logs

```bash
# View log file
cat /home/pi/solar_panel_log.txt

# Follow log in real-time
tail -f /home/pi/solar_panel_log.txt
```

---

## 🤖 Auto-Start on Boot (Optional)

To run automatically when Pi starts:

1. Create systemd service:
```bash
sudo nano /etc/systemd/system/solar-panel.service
```

2. Paste this:
```ini
[Unit]
Description=Solar Panel Dust Detection
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/solar_panel_scripts
ExecStart=/usr/bin/python3 /home/pi/solar_panel_scripts/solar_panel_monitor.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

3. Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable solar-panel.service
sudo systemctl start solar-panel.service
```

4. Check status:
```bash
sudo systemctl status solar-panel.service
```

---

## 🔧 Troubleshooting

### Camera Issues
- Check: `ls /dev/video*`
- Try: `sudo usermod -a -G video pi` (then reboot)

### Model Not Found
- Verify path: `ls -la "/home/pi/solar classifire/"`
- Check spelling (note the space in "solar classifire")

### Servo Not Moving
- Check wiring to GPIO 18
- Check power supply
- Try running with sudo: `sudo python3 3_test_servo.py`

### Permission Denied
- Run with sudo: `sudo python3 [script].py`
- Or add user to gpio group: `sudo usermod -a -G gpio pi`

---

## 📊 System Workflow

```
1. Capture image from camera
2. Run classification model
3. If DUSTY → Trigger servo cleaning
4. If CLEAN → Do nothing
5. Log results
6. Wait for check interval
7. Repeat
```

---

## 🎯 Next Steps

1. ✅ Test each component individually (tests 1-3)
2. ✅ Run system once to verify end-to-end
3. ✅ Adjust check interval as needed
4. ✅ Set up auto-start (optional)
5. ✅ Monitor logs to ensure it's working

---

**Questions? Issues? Check the logs first!**
