# Solar Panel Dust Detection System - CSI Camera Version

## 📁 Files Overview

1. **1_test_camera.py** - Test CSI camera with picamera2
2. **2_test_model.py** - Test classification model
3. **3_test_servo.py** - Test servo motor
4. **solar_panel_monitor.py** - Main monitoring system

---

## 🚀 Setup Instructions

### Step 1: Verify CSI Camera Works

```bash
# Test with rpicam-hello (should show camera preview)
rpicam-hello

# Test capturing image
rpicam-still -o test.jpg --timeout 2000
```

If these work, your camera is ready!

### Step 2: Install Dependencies

```bash
# Install required packages
pip install ultralytics --break-system-packages

# picamera2 should already be installed on Raspberry Pi OS
# If not, install it:
sudo apt install -y python3-picamera2
```

### Step 3: Copy Files to Raspberry Pi

Copy all these files to:
```
/home/pi/solar_panel_scripts/
```

### Step 4: Make Scripts Executable

```bash
cd /home/pi/solar_panel_scripts/
chmod +x *.py
```

---

## 🧪 Testing (Run in Order)

### Test 1: CSI Camera
```bash
python3 1_test_camera.py
```
**Expected:** Camera initializes, captures image, saves to `/home/pi/camera_test.jpg`

### Test 2: Classification Model
```bash
python3 2_test_model.py
```
**Expected:** Model loads, captures image from camera, classifies as "clean" or "dusty"

### Test 3: Servo Motor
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
- Capture one image from CSI camera
- Classify it (clean/dusty)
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

# Check every 2 minutes (120 seconds) - for testing
python3 solar_panel_monitor.py --interval 120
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

# View last 20 lines
tail -n 20 /home/pi/solar_panel_log.txt
```

---

## 🤖 Auto-Start on Boot (Optional)

To run automatically when Pi starts:

### Method 1: Using systemd service

1. Create service file:
```bash
sudo nano /etc/systemd/system/solar-panel.service
```

2. Paste this content:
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

5. View logs:
```bash
sudo journalctl -u solar-panel.service -f
```

### Method 2: Using crontab (simpler)

```bash
# Edit crontab
crontab -e

# Add this line at the end:
@reboot sleep 30 && /usr/bin/python3 /home/pi/solar_panel_scripts/solar_panel_monitor.py >> /home/pi/solar_panel_startup.log 2>&1
```

This will start the monitor 30 seconds after boot.

---

## 🔧 Troubleshooting

### Camera Issues

**Problem:** Camera not detected
```bash
# Check if rpicam-hello works
rpicam-hello

# If not, check camera connection and reboot
sudo reboot
```

**Problem:** picamera2 import error
```bash
# Install picamera2
sudo apt update
sudo apt install -y python3-picamera2 python3-libcamera
```

### Model Issues

**Problem:** Model file not found
```bash
# Check the path (note the space in folder name!)
ls -la "/home/pi/solar classifire/"

# If needed, fix the MODEL_PATH in the script
```

### Servo Issues

**Problem:** Servo not moving
- Check wiring to GPIO 18
- Check power supply (servos need external 5V)
- Try running with sudo: `sudo python3 3_test_servo.py`

**Problem:** Permission denied on GPIO
```bash
# Add user to gpio group
sudo usermod -a -G gpio pi

# Then logout and login again
```

### General Issues

**Problem:** Script crashes or freezes
```bash
# Check the log file
tail -n 50 /home/pi/solar_panel_log.txt

# Run in test mode to debug
python3 solar_panel_monitor.py --once
```

---

## 📊 System Workflow

```
1. Initialize CSI camera with picamera2
2. Capture image from camera
3. Run YOLO classification model
4. Check result:
   - If DUSTY → Trigger servo cleaning (3 wipes)
   - If CLEAN → Do nothing
5. Log result with timestamp
6. Wait for CHECK_INTERVAL seconds
7. Repeat from step 2
```

---

## 🎯 Testing Checklist

Before deploying outdoors:

- [ ] Test 1: Camera captures clear images
- [ ] Test 2: Model classifies correctly (test with clean and dusty panels)
- [ ] Test 3: Servo moves smoothly through full range
- [ ] Test 4: Run system once successfully (`--once` flag)
- [ ] Test 5: Run for 15 minutes with short interval to verify continuous operation
- [ ] Test 6: Check log file is being written
- [ ] Test 7: Verify cleaning triggers when panel is dusty
- [ ] Final: Mount camera and servo in outdoor position

---

## 💡 Tips

1. **Test intervals:** Start with `--interval 60` (1 minute) for testing, then increase to 300 (5 min) for production

2. **Monitor performance:** Watch the log file to see how accurate the classification is

3. **Adjust wipe cycles:** If 3 wipes isn't enough, increase `WIPE_CYCLES` in the config

4. **Camera positioning:** Make sure camera has clear view of panel and is securely mounted

5. **Weatherproofing:** Even though you're using CSI camera, protect the Pi and servo from weather!

---

**System is ready to deploy! Start with Test 1 and work through each test.** 🚀
