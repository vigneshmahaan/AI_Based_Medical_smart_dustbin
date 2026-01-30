# Medical Waste Classification AI Server

A complete AI system for classifying medical waste into 4 categories: cotton, needle, syringe, and bandage.

**System Architecture:**
```
ESP32-CAM → WiFi → Flask Server → AI Model → ESP8266 NodeMCU
(Image)              (Inference)   (Result)
```

## 📋 Features

- ✅ Transfer learning with MobileNetV2 (pre-trained on ImageNet)
- ✅ Trains only classifier head (fast and accurate)
- ✅ Image classification into 4 medical waste classes
- ✅ Flask REST API for image upload
- ✅ Sends classification results to ESP8266 via HTTP POST
- ✅ Detailed logging and status monitoring
- ✅ Configurable ESP8266 IP address

## 🛠️ System Requirements

- **OS:** Windows, Linux, or macOS
- **Python:** 3.8 or higher
- **RAM:** 4GB minimum (8GB recommended)
- **Storage:** 500MB for model and dependencies

## 📁 Project Structure

```
AI_SERVER/
├── dataset/
│   ├── cotton/          # Medical cotton images
│   ├── needle/          # Needle images
│   ├── syringe/         # Syringe images
│   └── bandage/         # Bandage images
├── model/
│   └── model.h5         # Trained model (created after training)
├── uploads/             # Temporary uploaded images (created during runtime)
├── train.py             # Training script
├── predict.py           # Inference module
├── app.py               # Flask server
├── requirements.txt     # Python dependencies
└── README.md            # This file
```

## 🚀 Quick Start

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Prepare Training Dataset

1. Create image folders:
   - `dataset/cotton/` - Put cotton images here
   - `dataset/needle/` - Put needle images here
   - `dataset/syringe/` - Put syringe images here
   - `dataset/bandage/` - Put bandage images here

2. **Image Requirements:**
   - Minimum 20 images per class (100+ recommended)
   - Supported formats: JPG, PNG, BMP
   - Any resolution (will be resized to 224×224)
   - Clear, well-lit images for best results

3. **Example Dataset Structure:**
   ```
   dataset/
   ├── cotton/
   │   ├── cotton_001.jpg
   │   ├── cotton_002.jpg
   │   └── ...
   ├── needle/
   │   ├── needle_001.jpg
   │   └── ...
   └── ...
   ```

### Step 3: Train the Model

Run training (one time only):

```bash
python train.py
```

**What happens:**
- Loads all images from dataset folders
- Resizes images to 224×224
- Uses MobileNetV2 (pre-trained on ImageNet)
- Trains only classifier head (transfer learning)
- Saves model to `model/model.h5`
- Displays accuracy metrics

**Training time:** ~5-15 minutes depending on dataset size

### Step 4: Configure ESP8266 IP Address

Edit `app.py` and find this section:

```python
# ESP8266 NodeMCU configuration (MODIFY THIS)
ESP8266_IP = "192.168.1.101"  # Change to your ESP8266 IP
```

Change `192.168.1.101` to your actual ESP8266 IP address.

### Step 5: Run the Flask Server

```bash
python app.py
```

**Output:**
```
╔════════════════════════════════════════════════════════════════╗
║       MEDICAL WASTE CLASSIFICATION - FLASK SERVER              ║
╚════════════════════════════════════════════════════════════════╝

[2024-01-28 10:30:45] [INFO] Initializing server...
[2024-01-28 10:30:45] [INFO] Flask port: 5000
[2024-01-28 10:30:45] [INFO] Upload folder: uploads
[2024-01-28 10:30:45] [INFO] ESP8266 target: 192.168.1.101:5000

[2024-01-28 10:30:46] [INFO] ✓ Model loaded successfully
[2024-01-28 10:30:46] [INFO]   Classes: cotton, needle, syringe, bandage

[2024-01-28 10:30:46] [INFO] Server starting on http://0.0.0.0:5000
```

The server is now ready to receive images!

## 📡 API Endpoints

### 1. Upload Image (POST /upload)

Receive image from ESP32-CAM, classify it, send result to ESP8266.

**Request:**
```
POST http://YOUR_LAPTOP_IP:5000/upload
Content-Type: image/jpeg
Body: Raw JPEG image bytes
```

**Response:**
```json
{
  "success": true,
  "class": "syringe",
  "confidence": "95.32%",
  "image_path": "uploads/image_20240128_103045.jpg",
  "image_info": {
    "width": 640,
    "height": 480,
    "size_bytes": 45232,
    "size_kb": 44.17
  },
  "esp8266_sent": true
}
```

### 2. Server Status (GET /status)

Get server configuration and model info.

**Request:**
```
GET http://YOUR_LAPTOP_IP:5000/status
```

**Response:**
```json
{
  "status": "running",
  "server_ip": "0.0.0.0",
  "server_port": 5000,
  "model": {
    "loaded": true,
    "classes": ["cotton", "needle", "syringe", "bandage"],
    "num_classes": 4
  },
  "esp8266_ip": "192.168.1.101",
  "esp8266_port": 5000,
  "esp8266_endpoint": "/result"
}
```

### 3. Home Page (GET /)

View server information in web browser.

**Access:** `http://YOUR_LAPTOP_IP:5000/`

## 🎯 File Descriptions

### train.py
- **Purpose:** Train the AI model (run ONCE)
- **What it does:**
  1. Loads images from dataset folders
  2. Resizes to 224×224 pixels
  3. Uses MobileNetV2 transfer learning
  4. Trains classifier layers
  5. Saves model to `model/model.h5`
- **Usage:** `python train.py`

### predict.py
- **Purpose:** Image classification inference module
- **Main functions:**
  - `load_trained_model()` - Load pre-trained model
  - `preprocess_image()` - Prepare image for prediction
  - `predict_class()` - Classify image and return class name
- **Used by:** app.py (Flask server)

### app.py
- **Purpose:** Flask REST API server
- **Features:**
  - Listens on port 5000
  - Receives images via HTTP POST
  - Runs inference using predict.py
  - Sends results to ESP8266
  - Detailed logging
- **Usage:** `python app.py`

## 🔧 Configuration

### Laptop Server Settings (app.py)

```python
FLASK_PORT = 5000              # Port number
UPLOAD_FOLDER = "uploads"      # Temporary image storage
MAX_IMAGE_SIZE_MB = 5          # Max image size
```

### ESP8266 Target (app.py)

```python
ESP8266_IP = "192.168.1.101"   # Change to your ESP8266 IP
ESP8266_PORT = 5000            # Change to your ESP8266 port
ESP8266_ENDPOINT = "/result"   # ESP8266 receives results here
```

### Training Settings (train.py)

```python
IMAGE_SIZE = 224               # Resize all images to this size
BATCH_SIZE = 32                # Batch size for training
EPOCHS = 20                    # Maximum training epochs
LEARNING_RATE = 0.001          # Adam optimizer learning rate
VALIDATION_SPLIT = 0.2         # 20% validation, 80% training
```

## 📊 Training Output Example

```
Checking dataset...
[COTTON] Found 50 images
[NEEDLE] Found 45 images
[SYRINGE] Found 55 images
[BANDAGE] Found 52 images
[OK] Dataset structure verified

Creating data generators...
[TRAINING] 162 training images
[VALIDATION] 40 validation images

Creating transfer learning model...
[LOADING] Loading MobileNetV2 pre-trained weights...
[FREEZING] Freezing base model weights...
[BUILDING] Building custom classification layers...

Training model...
Epoch 1/20
5/5 [==============================] - 15s 3s/step - loss: 1.2341 - accuracy: 0.5185
Epoch 2/20
5/5 [==============================] - 10s 2s/step - loss: 0.8765 - accuracy: 0.7531
...

Evaluating model...
8/8 [==============================] - 3s 400ms/step - loss: 0.4532 - accuracy: 0.8750

[RESULTS] Validation Loss: 0.4532
[RESULTS] Validation Accuracy: 0.8750
[RESULTS] Accuracy Percentage: 87.50%

Model saved to: model/model.h5
```

## 🐛 Troubleshooting

### Model Not Found
**Error:** `[ERROR] Model file not found: model/model.h5`

**Solution:** Run `python train.py` to train the model first.

### Import Error: tensorflow not found
**Error:** `ModuleNotFoundError: No module named 'tensorflow'`

**Solution:**
```bash
pip install --upgrade tensorflow
```

### ESP8266 Not Receiving Results
**Error:** `[ERROR] Could not connect to ESP8266 at 192.168.1.101:5000`

**Solutions:**
1. Check ESP8266 IP address in `app.py`
2. Make sure ESP8266 is powered on and connected to WiFi
3. Make sure ESP8266 server is running on port 5000
4. Check firewall settings

### Image Upload Fails
**Error:** `413 Request Entity Too Large`

**Solution:** Images are too large. Increase `MAX_IMAGE_SIZE_MB` in app.py:
```python
MAX_IMAGE_SIZE_MB = 10  # Allow 10MB
```

### Low Accuracy
**Solutions:**
1. Add more training images (200+ per class recommended)
2. Ensure images are clear and well-lit
3. Retrain the model with more epochs
4. Increase batch size

## 📈 Improving Model Performance

### Add More Training Data
- Use different angles, lighting, backgrounds
- Aim for 200+ images per class
- Retrain with: `python train.py`

### Fine-tune Training Parameters (train.py)
```python
EPOCHS = 30                 # More epochs
BATCH_SIZE = 16             # Smaller batches
LEARNING_RATE = 0.0005      # Lower learning rate
```

### Data Augmentation
The model uses automatic data augmentation:
- Random rotation (±20°)
- Random shifts (±20%)
- Random zoom (±20%)
- Random shear (±20%)
- Horizontal flip

## 🔐 Security Notes

- Change ESP8266_IP to actual IP
- Use on local network only
- Don't expose server to internet directly
- Validate image files before processing

## 📝 Log Output

Server logs show detailed information:

```
[2024-01-28 10:35:22] [INFO] Received upload request
[2024-01-28 10:35:22] [DEBUG] Image size: 0.45 MB
[2024-01-28 10:35:22] [INFO] Saving image...
[2024-01-28 10:35:22] [INFO] Image saved: uploads/image_20240128_103522.jpg
[2024-01-28 10:35:22] [INFO] Running image classification...
[2024-01-28 10:35:24] [INFO] PREDICTION RESULT: syringe (96.45%)
[2024-01-28 10:35:24] [INFO] Sending result to ESP8266...
[2024-01-28 10:35:24] [INFO] Result sent to ESP8266: syringe (96.45%)
```

## 📞 Support

For issues:
1. Check the logs in terminal
2. Read error messages carefully
3. Verify all files exist
4. Check network connectivity
5. Ensure all dependencies are installed

## 📄 License

This project is for educational and research purposes.

## ✨ Version Info

- **Python:** 3.8+
- **TensorFlow:** 2.10.0
- **Flask:** 2.2.2
- **OpenCV:** 4.6.0
- **Created:** January 2026
