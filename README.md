# OptiSolar

OptiSolar is a Raspberry Pi prototype that detects dust on a solar panel and runs a servo-driven wiper when cleaning is needed. A CSI camera captures the panel, and an ONNX classifier labels each image as **clean** or **dusty**. The command-line monitor handles unattended checks. The Flask dashboard adds a live camera view, classification results, cleaning controls, settings, and logs.

[![OptiSolar poster showing the prototype, monitoring workflow, and experiment results](images/optisolar-poster.png)](images/optisolar-poster.png)

See the [image gallery](#image-gallery) for the prototype and earlier poster designs.

## Raspberry Pi setup

Use a Raspberry Pi running 64-bit Raspberry Pi OS, a compatible CSI camera and ribbon cable, and a servo-driven wiper. With the Pi powered off, connect the camera. Connect the servo signal to **BCM GPIO 18** (physical pin 12). Use a supply rated for the servo and connect its ground to the Pi ground. Keep the wiper clear of the panel until you have confirmed its travel. [Raspberry Pi camera documentation](https://www.raspberrypi.com/documentation/accessories/camera-software.html) · [GPIO Zero servo documentation](https://gpiozero.readthedocs.io/en/stable/api_output.html#servo)

### Install the software

```bash
sudo apt update
sudo apt install -y git python3-venv python3-picamera2 python3-gpiozero python3-lgpio python3-opencv

git clone https://github.com/Forney2ney/OptiSolar.git
cd OptiSolar
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install onnxruntime "Flask==3.0.0" "Flask-SocketIO==5.3.5"

rpicam-hello --list-cameras
rpicam-still --nopreview --timeout 2000 -o /tmp/optisolar-camera.jpg
```

The virtual environment inherits Raspberry Pi OS camera and GPIO packages. Install the remaining dependencies inside the environment. [Picamera2 installation guide](https://pip-assets.raspberrypi.com/categories/652-raspberry-pi-camera-module-2/documents/RP-008156-DS-7-picamera2-manual.pdf#page=8)

### Confirm the paths

The monitor and dashboard load the ONNX model from the checkout and write runtime data to `~/.local/state/optisolar/`. If you wire the servo to a different pin, update `SERVO_PIN` in the entry point you use.

### Run the monitor

With the virtual environment active and the working directory at the repository root, run a single check first. The servo moves to its midpoint during initialization and can wipe during this check if the panel is classified as dusty.

```bash
python solar_panel_scripts/solar_panel_monitor.py --once
```

For continuous monitoring, set the interval in seconds. The default is 300 seconds, with three wipes per cleaning cycle. Read the log from a second terminal. Press **Ctrl+C** in the monitor terminal to stop it and release the hardware.

```bash
python solar_panel_scripts/solar_panel_monitor.py --interval 300
tail -n 20 "$HOME/.local/state/optisolar/solar_panel_log.txt"
```

### Run the dashboard

Stop the command-line monitor before starting the dashboard. Each opens the same camera and servo. From the repository root with the virtual environment active, enter a new dashboard password and generate a Flask session key. This example uses the default username `admin`.

```bash
read -r -s -p "Dashboard password: " OPTISOLAR_DASHBOARD_PASSWORD
printf '\n'
export OPTISOLAR_DASHBOARD_PASSWORD
export OPTISOLAR_DASHBOARD_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python solar_dashboard/app.py
```

The dashboard listens on the Pi at `http://127.0.0.1:5000`. To open it from another computer, run the following there, replacing `your-pi-user@your-pi-host` with your Pi's SSH login. Leave the terminal open.

```bash
ssh -N -L 5000:127.0.0.1:5000 your-pi-user@your-pi-host
```

Open `http://127.0.0.1:5000` in your browser and sign in. Use **Check Now** to run a single classification, **Manual Clean** to move the wiper, or **Start Auto Monitor** to schedule regular checks. Automatic monitoring starts paused.

## Project files

| Path | Contents |
| --- | --- |
| [`solar_panel_scripts/`](solar_panel_scripts/) | Command-line monitor and camera, model, and servo diagnostics |
| [`solar_dashboard/`](solar_dashboard/) | Flask dashboard, HTML templates, and dependencies |
| [`solar classifire/`](solar%20classifire/) | ONNX model used by the Pi and PyTorch model weights |
| [`Downloads/`](Downloads/) | Classifier training notebooks and earlier project scripts |
| [`extracted_archives/`](extracted_archives/) | Recovered dashboard and monitor snapshots |
| [`images/`](images/) | Prototype images and research posters |

## Image gallery

- [Prototype photo](images/optisolar-prototype.png)
- [Prototype rendering](images/optisolar-rendering.png)
- [OptiSolar research poster](images/optisolar-poster.png) · [JPEG export](images/optisolar-poster.jpg)
- [October 18 poster](images/optisolar-poster-1810.png)
- [October 17 poster](images/optisolar-poster-1710.png)
- [September 27 poster revision](images/optisolar-poster-279-revision.png)
- [September 27 poster](images/optisolar-poster-279.png)