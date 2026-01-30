# Complete Medical Waste Classification System - Integration Guide

This document explains how all three components (ESP32-CAM, AI Server, and ESP8266 NodeMCU) work together to create a complete automated waste sorting system.

## 📊 System Architecture Overview

```
┌─────────────────────┐
│   ESP32-CAM         │
│  (Image Capture)    │
│  Port: None         │
└──────────┬──────────┘
           │ WiFi HTTP POST
           │ /upload (image)
           ↓
┌─────────────────────────────────────┐
│  Laptop - Flask AI Server           │
│  (Image Classification)             │
│  Port: 5000                         │
│  Endpoint: POST /upload             │
│  Response: class + confidence       │
└──────────┬──────────────────────────┘
           │ WiFi HTTP POST
           │ /result (JSON)
           ↓
┌─────────────────────┐
│  ESP8266 NodeMCU    │
│  (Servo Control)    │
│  Port: 80           │
│  Endpoint: /result  │
└─────────────────────┘
           │
           ├─→ PCA9685 (I2C)
           │   └─→ 4x Servos
           │       (Cotton, Needle, Syringe, Bandage)
           │
           └─→ TFT Display (SPI)
               (Show detected waste + bin number)
```

## 🔄 Complete Data Flow

### Step 1: Image Capture (ESP32-CAM)
```
ESP32-CAM Code: ESP32_CAM_WiFi_Upload.ino
────────────────────────────────────────

Every 5 seconds:
1. Capture JPEG image from OV2640 camera
2. Connect to WiFi (auto-reconnect if needed)
3. Build HTTP POST request
4. Send to Flask server
   
   POST http://[LAPTOP_IP]:5000/upload
   Content-Type: image/jpeg
   Body: [JPEG binary data]

Logs:
[IMG] Capturing image...
[IMG] Image captured: 45232 bytes
[UPLOAD] Connecting to server: http://192.168.1.100:5000/upload
[UPLOAD] Image uploaded successfully!
```

### Step 2: Image Classification (Flask Server)
```
AI Server: app.py (Flask)
───────────────────────────

When /upload endpoint receives image:

1. Save image to uploads/ folder
2. Call predict.py
   ├─ Load pre-trained model (model/model.h5)
   ├─ Preprocess image (resize to 224×224)
   ├─ Run inference
   └─ Return class + confidence

3. Build JSON response
   {"class": "syringe", "confidence": "96.45%"}

4. Send HTTP POST to ESP8266
   POST http://[ESP8266_IP]:80/result
   Content-Type: application/json
   Body: {"class": "syringe", "confidence": "96.45%"}

5. Return response to ESP32-CAM
   {"success": true, "class": "syringe", ...}

Logs:
[INFO] Received upload request
[IMG] Preprocessing image: uploads/image_20240128_103522.jpg
[PREDICT] Running inference...
[PREDICT] Predicted class: syringe
[PREDICT] Confidence: 96.45%
[UPLOAD] Sending result to ESP8266...
[INFO] Result sent to ESP8266: syringe (96.45%)
```

### Step 3: Servo Activation & Display (ESP8266)
```
ESP8266 Code: ESP8266_Servo_TFT_Controller.ino
────────────────────────────────────────────────

When /result endpoint receives classification:

1. Parse JSON payload
   {"class": "syringe", "confidence": "96.45%"}

2. Find corresponding servo channel
   ├─ "cotton"   → CH0, Bin #1
   ├─ "needle"   → CH1, Bin #2
   ├─ "syringe"  → CH2, Bin #3
   └─ "bandage"  → CH3, Bin #4

3. Open servo via PCA9685 I2C
   ├─ Send PWM pulse: 1500 µs (90°)
   ├─ Keep open for 5 seconds
   └─ Close automatically (1000 µs, 0°)

4. Display on TFT
   ├─ Show waste type (large text)
   ├─ Show bin number
   └─ Show countdown timer

5. Send response to Flask
   {"status":"ok", "class":"syringe"}

Logs:
[HTTP] POST /result received
[HTTP] Body: {"class": "syringe", "confidence": "96.45%"}
[SERVO] Waste type: syringe
[SERVO] Opening: Syringe (CH2, Bin #3)
[SERVO] CH2 pulse: 1500 µs -> PWM: 307
```

## 🛠️ Setup Instructions

### Prerequisites
- Windows PC with Python 3.8+
- ESP32-CAM with micro-USB module
- ESP8266 NodeMCU
- PCA9685 servo expander
- TFT display
- 4x servo motors
- WiFi network

### Part 1: Laptop Setup (AI Server)

1. **Create project directory**
   ```bash
   mkdir AI_SERVER
   cd AI_SERVER
   ```

2. **Copy all AI Server files**
   - train.py
   - predict.py
   - app.py
   - requirements.txt
   - Create dataset/ folder with cotton/, needle/, syringe/, bandage/ subfolders

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Prepare training dataset**
   - Add 100+ images to each class folder
   - Organize: dataset/cotton/, dataset/needle/, etc.

5. **Train the model (one time only)**
   ```bash
   python train.py
   ```
   This creates model/model.h5

6. **Find laptop IP address**
   ```bash
   ipconfig
   ```
   Look for "IPv4 Address" (e.g., 192.168.1.100)

### Part 2: ESP32-CAM Setup

1. **Install Arduino IDE and ESP32 board**
   - Tools → Board Manager → Search "esp32" → Install

2. **Select board: ESP32 Wrover Module**

3. **Edit ESP32_CAM_WiFi_Upload.ino**
   ```cpp
   const char* WIFI_SSID = "YOUR_NETWORK";
   const char* WIFI_PASS = "YOUR_PASSWORD";
   const char* SERVER_IP = "192.168.1.100";     // Your laptop IP
   const int SERVER_PORT = 5000;
   ```

4. **Compile and upload**
   - Use ESP32-CAM-MB module via micro-USB
   - Upload will auto-start when powered via USB

5. **Monitor on Serial (115200 baud)**

### Part 3: ESP8266 Setup

1. **Install Arduino IDE and ESP8266 board**
   - Tools → Board Manager → Search "esp8266" → Install

2. **Select board: NodeMCU 1.0 (ESP-12E Module)**

3. **Edit ESP8266_Servo_TFT_Controller.ino**
   ```cpp
   const char* WIFI_SSID = "YOUR_NETWORK";
   const char* WIFI_PASS = "YOUR_PASSWORD";
   
   // Find ESP8266 IP address from Serial output
   ```

4. **Compile and upload via USB**

5. **Monitor on Serial (115200 baud) to find ESP8266 IP**

### Part 4: Find Device IP Addresses

**Laptop IP:**
```bash
ipconfig
# Look for IPv4 Address: 192.168.1.xxx
```

**ESP32-CAM IP:**
- Open Serial Monitor
- Look for: `[WiFi] IP Address: 192.168.1.xxx`

**ESP8266 IP:**
- Open Serial Monitor
- Look for: `[WiFi] IP Address: 192.168.1.xxx`

### Part 5: Update Configuration Files

**1. ESP32-CAM (ESP32_CAM_WiFi_Upload.ino)**
```cpp
const char* SERVER_IP = "192.168.1.100";      // Laptop IP
const int SERVER_PORT = 5000;
```

**2. Flask Server (app.py)**
```python
ESP8266_IP = "192.168.1.101"      # ESP8266 IP
ESP8266_PORT = 80
```

## 🚀 Running the System

### Terminal 1: Start Flask Server
```bash
cd AI_SERVER
python app.py
```
Output:
```
[2024-01-28 10:30:46] [INFO] Server starting on http://0.0.0.0:5000
[2024-01-28 10:30:46] [INFO] ✓ Model loaded successfully
[2024-01-28 10:30:46] [INFO] ESP8266 target: 192.168.1.101:80
```

### Terminal 2: Monitor ESP32-CAM
- Open Arduino IDE Serial Monitor
- Select port: COM3 (or corresponding)
- Baud rate: 115200
- Watch image capture and upload logs

### Terminal 3: Monitor ESP8266
- Open another Arduino IDE Serial Monitor
- Select port: COM4 (or corresponding)
- Baud rate: 115200
- Watch servo activation logs

### Hardware: Power Everything
1. ESP32-CAM: Plug into micro-USB (from laptop or power adapter)
2. ESP8266: Plug into micro-USB
3. PCA9685: Power from external 5V supply
4. Servos: Power from external 5V supply (NOT from ESP8266)

## 📈 Complete Workflow Timeline

```
T=0s    [ESP32-CAM]     Captures image (JPEG 640×480)
T=1s    [ESP32-CAM]     Connects to WiFi
T=2s    [ESP32-CAM]     Sends image to Flask (/upload)
        │
T=2.5s  [Flask]         Receives image
T=2.6s  [Flask]         Preprocesses image
T=3s    [Flask]         Runs inference (MobileNetV2)
T=3.2s  [Flask]         Gets prediction: "syringe 96.45%"
T=3.3s  [Flask]         Sends to ESP8266 (/result)
        │
T=3.5s  [ESP8266]       Receives JSON
T=3.6s  [ESP8266]       Parses waste type "syringe"
T=3.7s  [ESP8266]       Activates servo CH2 (90°)
T=3.8s  [ESP8266]       Updates TFT display
T=3.9s  [ESP8266]       Servo opens bin for waste
        │
T=8.9s  [ESP8266]       5 seconds elapsed
T=9s    [ESP8266]       Closes servo (0°)
T=9.1s  [ESP8266]       Updates display to "Ready"
        │
T=10s   [ESP32-CAM]     Next capture cycle starts
```

## 🧪 Testing & Verification

### Test 1: Check WiFi Connectivity

**ESP32-CAM:**
```
Serial Monitor Output:
[WiFi] Connected successfully!
[WiFi] IP Address: 192.168.1.50
```

**ESP8266:**
```
Serial Monitor Output:
[WiFi] ✓ Connected to WiFi
[WiFi] IP Address: 192.168.1.101
```

### Test 2: Check Flask Server

Open browser and go to:
```
http://192.168.1.100:5000/status
```

Response:
```json
{
  "status": "running",
  "server_port": 5000,
  "model": {
    "loaded": true,
    "classes": ["cotton", "needle", "syringe", "bandage"]
  },
  "esp8266_ip": "192.168.1.101"
}
```

### Test 3: Check PCA9685 Connection

**ESP8266 Serial Monitor:**
```
[PCA9685] Scanning I2C bus...
[PCA9685] ✓ PCA9685 found at 0x40
[PCA9685] ✓ PCA9685 initialized
[PCA9685] All servos initialized to closed position
```

### Test 4: Manual API Test

Use PowerShell to send test request:

```powershell
$body = @{
    class = "syringe"
    confidence = "96.45%"
} | ConvertTo-Json

$params = @{
    Uri = "http://192.168.1.101/result"
    Method = "POST"
    ContentType = "application/json"
    Body = $body
}

Invoke-WebRequest @params
```

### Test 5: End-to-End Test

1. **Power everything on** (Laptop, ESP32-CAM, ESP8266, servos)
2. **Start Flask server** on laptop
3. **Monitor all three serial outputs**
4. **Wait for ESP32-CAM to capture image**
5. **Observe:**
   - ESP32-CAM: Image uploaded ✓
   - Flask: Classification result ✓
   - ESP8266: Servo activated ✓
   - TFT: Waste type displayed ✓

## 🔍 Troubleshooting Integration Issues

### Problem: ESP32-CAM can't reach Flask Server
**Symptoms:** `[UPLOAD] ERROR: HTTP request failed`

**Solutions:**
1. Check laptop IP: `ipconfig`
2. Verify Server IP in ESP32-CAM code
3. Check if Flask server is running
4. Check if devices are on same WiFi network
5. Test with curl: `curl http://192.168.1.100:5000/status`

### Problem: Flask can't reach ESP8266
**Symptoms:** `[UPLOAD] ERROR: Could not connect to ESP8266`

**Solutions:**
1. Check ESP8266 IP: Look at ESP8266 serial output
2. Verify ESP8266_IP in app.py
3. Check if ESP8266 server is running
4. Test with curl: `curl http://192.168.1.101/status`

### Problem: Servo doesn't activate
**Symptoms:** ESP8266 receives data but servo doesn't move

**Solutions:**
1. Check PCA9685 I2C connection (D2/D1)
2. Check external 5V power to PCA9685
3. Check servo signal wires connected to PCA9685 channels
4. Verify servo pulse calculation (1500 µs = 90°)
5. Test manually with servo library

### Problem: Classification is wrong
**Symptoms:** Model predicts wrong class

**Solutions:**
1. Add more training data (200+ per class)
2. Ensure training images are clear and well-lit
3. Retrain model: `python train.py`
4. Increase epochs or learning rate
5. Check image preprocessing (224×224 resize)

### Problem: TFT doesn't display anything
**Symptoms:** TFT is black or no text

**Solutions:**
1. Check SPI connections (CS, DC, RST, MOSI, SCK)
2. Verify pin numbers match: CS=D8, DC=D4, RST=D3, MOSI=D7, SCK=D5
3. Check display power (3V3 and GND)
4. Test with simple TFT example code first

## 📊 Performance Metrics

| Component | Action | Time |
|-----------|--------|------|
| ESP32-CAM | Capture image | 0.2s |
| ESP32-CAM | Connect WiFi | 1-2s |
| ESP32-CAM | Upload image (45KB) | 1-2s |
| Flask | Receive image | 0.1s |
| Flask | Preprocess image | 0.1s |
| Flask | Inference (MobileNetV2) | 0.5-1s |
| Flask | Send to ESP8266 | 0.2s |
| ESP8266 | Receive & parse JSON | 0.1s |
| ESP8266 | Activate servo | 0.2s |
| **Total** | **Complete cycle** | **~4-6s** |

## 🔐 Network Security Notes

- System uses HTTP (not HTTPS) - suitable for local network only
- All devices must be on same WiFi network
- Don't expose to internet directly
- Add authentication if deploying publicly

## 📚 File Reference

| File | Purpose | Location |
|------|---------|----------|
| ESP32_CAM_WiFi_Upload.ino | Image capture & upload | d:\ai_dust_2\ |
| train.py | Model training | d:\ai_dust_2\AI_SERVER\ |
| predict.py | Image inference | d:\ai_dust_2\AI_SERVER\ |
| app.py | Flask server & routing | d:\ai_dust_2\AI_SERVER\ |
| ESP8266_Servo_TFT_Controller.ino | Servo & display control | d:\ai_dust_2\ |
| model.h5 | Trained model | d:\ai_dust_2\AI_SERVER\model\ |

## ✨ System Benefits

✅ **Automated:** No manual intervention required  
✅ **Real-time:** 4-6 second complete cycle  
✅ **Scalable:** Can add more devices to network  
✅ **Reliable:** Auto-reconnect and error handling  
✅ **Monitorable:** Detailed logging on all components  
✅ **Extensible:** Easy to add new waste classes  
✅ **Demo-safe:** All code has safeguards and timeouts  

## 🎯 Next Steps

1. ✅ Set up all hardware connections
2. ✅ Prepare training dataset
3. ✅ Train the model
4. ✅ Find device IP addresses
5. ✅ Update configuration in all files
6. ✅ Upload code to ESP32-CAM and ESP8266
7. ✅ Start Flask server
8. ✅ Monitor all serial outputs
9. ✅ Test end-to-end workflow
10. ✅ Optimize and deploy

---

**Version:** 1.0  
**Date:** January 28, 2026  
**Status:** Production Ready ✓
