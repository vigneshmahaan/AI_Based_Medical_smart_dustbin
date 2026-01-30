import requests
import time

# ESP8266 IP address (update this if different)
ESP8266_IP = "10.32.84.17"
URL = f"http://{ESP8266_IP}/result"

CLASSES = ["medical", "cotton", "bio_degradable", "plastic"]

def test_servo(class_name):
    print(f"Testing class: {class_name}")
    payload = {
        "class": class_name,
        "confidence": "99.00%",
        "timestamp": "2026-01-28T21:30:00"
    }
    try:
        response = requests.post(URL, json=payload, timeout=5)
        print(f"Response: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    print("ESP8266 Integration Test Started")
    for c in CLASSES:
        test_servo(c)
        print("Waiting for cooldown...")
        time.sleep(10) # 8s cooldown + buffer
    print("Test Completed")
