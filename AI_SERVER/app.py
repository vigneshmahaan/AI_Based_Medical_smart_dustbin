"""
Medical Waste Classification - Live Stream Client
================================================
This script connects to the ESP32-CAM MJPEG stream, performs real-time
classification, and triggers the ESP8266 servos.

Features:
- Connects to http://<ESP32_IP>/stream
- Live video window with OpenCV
- Real-time AI classification overlay
- Automatic servo triggering on ESP8266
- Multi-class support (Medical, Cotton, Bio-degradable, Plastic)

Usage:
1. Update ESP32_IP and ESP8266_IP below
2. Run: python app.py
"""

import cv2
import requests
import numpy as np
import time
from datetime import datetime
import threading
import os

# Import prediction module
from predict import predict_frame, get_class_names

# ============================================================================
# CONFIGURATION
# ============================================================================

# Device IPs
ESP32_IP = "10.32.84.172"       # <--- SET THIS TO YOUR ESP32-CAM IP!
ESP8266_IP = "10.32.84.17"  # ESP8266 NodeMCU IP (Servo Controller)

# Stream Settings
STREAM_URL = f"http://{ESP32_IP}/stream"
ESP8266_URL = f"http://{ESP8266_IP}/result"

# Classification Settings
DETECTION_INTERVAL = 0.5  # Run AI every 0.5 seconds
CONFIDENCE_THRESHOLD = 85.0  # Min % to trigger servo (increased for accuracy)
COOLDOWN_PERIOD = 8.0         # Seconds to wait between triggers

# ============================================================================
# GLOBAL VARIABLES
# ============================================================================
last_trigger_time = 0
last_detection_time = 0
current_prediction = "Waiting..."
current_confidence = 0.0
last_triggered_class = None
trigger_count = 0
motion_detected = False
object_present = False



# ============================================================================
# FUNCTION: Send Trigger to ESP8266
# ============================================================================
def trigger_servo(class_name, confidence):
    global last_trigger_time, last_triggered_class
    
    # Cooldown check
    if time.time() - last_trigger_time < COOLDOWN_PERIOD:
        return
    
    # Don't trigger same class again
    if class_name == last_triggered_class and time.time() - last_trigger_time < COOLDOWN_PERIOD * 2:
        return
        
    def send_request():
        global last_trigger_time, last_triggered_class
        try:
            print(f"\n🎯 [TRIGGER] Detected {class_name.upper()} - Opening servo...")
            payload = {
                'class': class_name,
                'confidence': f"{confidence:.2f}%",
                'timestamp': datetime.now().isoformat()
            }
            res = requests.post(ESP8266_URL, json=payload, headers={'Content-Type': 'application/json'}, timeout=3)
            if res.status_code == 200:
                print(f"✓ [OK] ESP8266 acknowledged: {class_name}\n")
                last_trigger_time = time.time()
                last_triggered_class = class_name
            else:
                print(f"✗ [ERROR] ESP8266 returned status {res.status_code}")
        except Exception as e:
            print(f"✗ [ERROR] Failed to connect to ESP8266: {e}")

    # Run in background to not freeze video
    threading.Thread(target=send_request).start()

# ============================================================================
# MAIN LOOP
# ============================================================================
def main():
    global current_prediction, current_confidence, last_detection_time
    global last_triggered_class
    
    print("\n" + "="*50)
    print(" MEDICAL WASTE LIVE DETECTION SYSTEM")
    print("="*50)
    
    if ESP32_IP == "0.0.0.0":
        print("[ERROR] Please set ESP32_IP in app.py to your ESP32-CAM's IP address!")
        return

    print(f"Connecting to ESP32-CAM: {STREAM_URL}")
    print(f"ESP8266 Controller  : {ESP8266_IP}")
    print("Press 'q' to exit")
    print("="*50 + "\n")

    while True: # Outer loop for reconnection
        try:
            # Connect to stream with a connect timeout of 5s and infinite read timeout for MJPEG
            stream = requests.get(STREAM_URL, stream=True, timeout=(5, None))
            if stream.status_code != 200:
                print(f"[ERROR] ESP32 returned status {stream.status_code}. Retrying in 3s...")
                time.sleep(3)
                continue
            
            print("[OK] Stream connected. Processing video...")
            bytes_buf = bytes()
            
            for chunk in stream.iter_content(chunk_size=4096): # Larger chunk size
                bytes_buf += chunk
                
                # Search for JPEG boundaries
                a = bytes_buf.find(b'\xff\xd8') # JPEG Start
                b = bytes_buf.find(b'\xff\xd9') # JPEG End
                
                if a != -1 and b != -1:
                    jpg = bytes_buf[a:b+2]
                    bytes_buf = bytes_buf[b+2:]
                    
                    # Prevent buffer from growing too large if frames are missed
                    if len(bytes_buf) > 100000:
                        bytes_buf = bytes()
                    
                    # Decode JPEG
                    frame = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
                    
                    if frame is not None:
                        # Continuous real-time detection
                        if time.time() - last_detection_time > DETECTION_INTERVAL:
                            result = predict_frame(frame)
                            if result['success']:
                                current_prediction = result['class']
                                current_confidence = result['confidence']
                                last_detection_time = time.time()
                                
                                # Trigger ONLY when:
                                # 1. Confidence is high enough
                                # 2. Class is different from last triggered
                                # 3. Cooldown has passed
                                if (current_confidence > CONFIDENCE_THRESHOLD and 
                                    current_prediction != last_triggered_class and
                                    time.time() - last_trigger_time > COOLDOWN_PERIOD):
                                    trigger_servo(current_prediction, current_confidence)
                        
                        # --- UI DRAWING ---
                        # Draw Header
                        cv2.rectangle(frame, (0,0), (640, 60), (45, 45, 45), -1)
                        cv2.putText(frame, "AI MEDICAL WASTE SORTER - LIVE", (10, 40), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
                        
                        # Draw Results
                        color = (0, 255, 0) if current_confidence > CONFIDENCE_THRESHOLD else (100, 100, 100)
                        label = f"{current_prediction.upper()} ({current_confidence:.1f}%)"
                        
                        cv2.rectangle(frame, (10, 70), (400, 130), (0, 0, 0), -1)
                        cv2.putText(frame, label, (20, 110), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2)
                        
                        # Status indicators
                        cd = COOLDOWN_PERIOD - (time.time() - last_trigger_time)
                        if cd > 0:
                            cv2.putText(frame, f"Cooldown: {int(cd)}s", (10, 450), 
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 100, 255), 2)
                        
                        # Motion indicator
                        motion_text = "MOTION: YES" if motion_detected else "MOTION: NO"
                        motion_color = (0, 255, 0) if object_present else (100, 100, 100)
                        cv2.putText(frame, motion_text, (450, 450), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, motion_color, 2)

                        # Show window
                        cv2.imshow("Medical Waste Live Feed", frame)
                        
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        print("Exiting...")
                        cv2.destroyAllWindows()
                        return

        except (requests.exceptions.ConnectionError, requests.exceptions.ReadTimeout) as e:
            print(f"[RETRY] Connection lost ({e}). Reconnecting in 3s...")
            cv2.destroyAllWindows()
            time.sleep(3)
        except Exception as e:
            print(f"[PANIC] Unexpected error: {e}")
            time.sleep(5)

if __name__ == "__main__":
    main()
