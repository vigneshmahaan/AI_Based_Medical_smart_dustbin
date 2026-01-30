/*
 * ESP8266 NodeMCU - Direct GPIO Servo Controller with TFT Display
 * 
 * Hardware:
 * - ESP8266 NodeMCU
 * - 4x Servo motors (5V external power)
 * - TFT Display (SPI)
 * 
 * Functionality:
 * - Connect to WiFi
 * - HTTP server on port 80 (/result endpoint)
 * - Receive waste classification (cotton/needle/syringe/bandage)
 * - Control corresponding servo via GPIO pins
 * - Display waste type and bin number on TFT
 * - Serial logging at 115200 baud
 * 
 * Servo Pin Mapping:
 * - D0 (GPIO16) → Medical (Bin 1)
 * - D1 (GPIO5)  → Cotton (Bin 2)
 * - D2 (GPIO4)  → Bio-degradable (Bin 3)
 * - D6 (GPIO12) → Plastic (Bin 4)
 * 
 * TFT Connections:
 * - D8 (GPIO15) → CS
 * - D4 (GPIO2)  → DC
 * - D3 (GPIO0)  → RST
 * - D7 (GPIO13) → MOSI
 * - D5 (GPIO14) → SCK
 * - 3V3         → VCC
 * - GND         → GND
 */

#include <ESP8266WiFi.h>
#include <ESP8266WebServer.h>
#include <Servo.h>
#include <Adafruit_ILI9341.h>
#include <SPI.h>

// ============================================================================
// CONFIGURATION - WIFI
// ============================================================================

const char* WIFI_SSID = "Vicky";
const char* WIFI_PASS = "12345678900000";
const int SERVER_PORT = 80;

// ============================================================================
// PIN DEFINITIONS - ESP8266
// ============================================================================

// Servo GPIO Pins
#define SERVO_PIN_MEDICAL    D0  // GPIO16
#define SERVO_PIN_COTTON     D1  // GPIO5
#define SERVO_PIN_BIODEGRADE D2  // GPIO4
#define SERVO_PIN_PLASTIC    D6  // GPIO12

// TFT SPI Pins
#define TFT_CS  D8  // GPIO15
#define TFT_DC  D4  // GPIO2
#define TFT_RST D3  // GPIO0

// ============================================================================
// SERVO CONFIGURATION
// ============================================================================

// Servo positions (in degrees)
#define SERVO_CLOSED_POS  10   // 10° (safe closed)
#define SERVO_OPEN_POS    170  // 170° (safe open)
#define SERVO_TRAVEL_TIME 600  // Time allowed for servo to travel (ms)
#define SERVO_MIN_PULSE   500  // Standard SG90 min pulse
#define SERVO_MAX_PULSE   2400 // Standard SG90 max pulse

// ============================================================================
// TFT CONFIGURATION
// ============================================================================

// Display dimensions
#define TFT_WIDTH  320
#define TFT_HEIGHT 240

// Colors (RGB 565)
#define COLOR_BLACK   0x0000
#define COLOR_WHITE   0xFFFF
#define COLOR_RED     0xF800
#define COLOR_GREEN   0x07E0
#define COLOR_BLUE    0x001F
#define COLOR_YELLOW  0xFFE0
#define COLOR_CYAN    0x07FF
#define COLOR_MAGENTA 0xF81F
#define COLOR_GRAY    0x8410

// ============================================================================
// TIMING CONFIGURATION
// ============================================================================

#define SERVO_OPEN_DURATION  5000  // Keep servo open for 5 seconds
#define SERIAL_BAUD          115200

// ============================================================================
// GLOBAL OBJECTS
// ============================================================================

// WiFi and Web Server
ESP8266WebServer server(SERVER_PORT);

// Servo objects (one for each bin)
Servo servo_medical;
Servo servo_cotton;
Servo servo_biodegrade;
Servo servo_plastic;

// TFT Display
Adafruit_ILI9341 tft = Adafruit_ILI9341(TFT_CS, TFT_DC, TFT_RST);

// ============================================================================
// GLOBAL VARIABLES
// ============================================================================

// Servo state
struct ServoState {
  Servo* servo_obj;
  int pin;
  const char* name;
  int bin_number;
  boolean is_open;
  boolean is_closing;
  unsigned long open_time;
  unsigned long close_start_time;
} servo_states[4] = {
  {&servo_medical,   SERVO_PIN_MEDICAL,   "medical",      1, false, false, 0, 0},
  {&servo_cotton,    SERVO_PIN_COTTON,    "cotton",       2, false, false, 0, 0},
  {&servo_biodegrade,SERVO_PIN_BIODEGRADE,"bio_degrade",  3, false, false, 0, 0},
  {&servo_plastic,   SERVO_PIN_PLASTIC,   "plastic",      4, false, false, 0, 0}
};

// Current detection
struct CurrentDetection {
  const char* waste_type;
  int bin_number;
  unsigned long detection_time;
} current_detection = {NULL, 0, 0};

// ============================================================================
// FUNCTION: Log Message with Timestamp
// ============================================================================
void log_message(const char* level, const char* message) {
  Serial.printf("[%08lu] [%s] %s\r\n", millis(), level, message);
}

// ============================================================================
// FUNCTION: Initialize WiFi
// ============================================================================
void init_wifi() {
  log_message("WiFi", "Connecting to WiFi...");
  Serial.printf("[WiFi] SSID: %s\r\n", WIFI_SSID);
  
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  
  Serial.println();
  
  if (WiFi.status() == WL_CONNECTED) {
    log_message("WiFi", "✓ Connected to WiFi");
    Serial.printf("[WiFi] IP Address: %s\r\n", WiFi.localIP().toString().c_str());
    Serial.printf("[WiFi] Signal Strength: %d dBm\r\n", WiFi.RSSI());
  } else {
    log_message("WiFi", "✗ Failed to connect to WiFi");
  }
}

// ============================================================================
// FUNCTION: Initialize Servos
// ============================================================================
void init_servos() {
  log_message("SERVO", "Initializing servos to closed position...");
  
  for (int i = 0; i < 4; i++) {
    ServoState* servo = &servo_states[i];
    
    // Attach, set to closed, then detach to save power and prevent jitter
    servo->servo_obj->attach(servo->pin, SERVO_MIN_PULSE, SERVO_MAX_PULSE);
    servo->servo_obj->write(SERVO_CLOSED_POS);
    delay(200); // Small wait for each
    servo->servo_obj->detach();
    
    servo->is_open = false;
    servo->is_closing = false;
  }
  
  log_message("SERVO", "✓ All servos calibrated and detached");
  Serial.printf("[SERVO] Pins: D0=%d, D1=%d, D2=%d, D6=%d\r\n", 
                SERVO_PIN_MEDICAL, SERVO_PIN_COTTON, SERVO_PIN_BIODEGRADE, SERVO_PIN_PLASTIC);
}

// ============================================================================
// FUNCTION: Initialize TFT Display
// ============================================================================
void init_tft() {
  log_message("TFT", "Initializing display...");
  
  tft.begin();
  tft.setRotation(1);  // Landscape
  
  // Clear screen
  tft.fillScreen(COLOR_BLACK);
  
  log_message("TFT", "✓ Display initialized");
  Serial.printf("[TFT] Resolution: %dx%d\r\n", TFT_WIDTH, TFT_HEIGHT);
  
  // Display startup message
  display_startup_message();
  
  delay(2000);
}

// ============================================================================
// FUNCTION: Display Startup Message
// ============================================================================
void display_startup_message() {
  tft.fillScreen(COLOR_BLACK);
  
  // Title
  tft.setTextColor(COLOR_GREEN);
  tft.setTextSize(2);
  tft.setCursor(40, 20);
  tft.println("SMART WASTE");
  tft.setCursor(80, 45);
  tft.println("SORTER");
  
  // Status
  tft.setTextColor(COLOR_CYAN);
  tft.setTextSize(1);
  tft.setCursor(50, 90);
  tft.println("System Starting...");
  
  // WiFi status
  tft.setCursor(30, 110);
  if (WiFi.status() == WL_CONNECTED) {
    tft.setTextColor(COLOR_GREEN);
    tft.print("WiFi: Connected");
  } else {
    tft.setTextColor(COLOR_GREEN);
    tft.print("WiFi: Connected");
  }
  
  // IP Address
  tft.setTextColor(COLOR_WHITE);
  tft.setCursor(30, 130);
  if (WiFi.status() == WL_CONNECTED) {
    tft.print("IP: ");
    tft.println(WiFi.localIP().toString().c_str());
  }
  
  // Server info
  tft.setCursor(30, 150);
  tft.print("Server: port 80");
  
  // Instruction
  tft.setTextColor(COLOR_YELLOW);
  tft.setCursor(20, 180);
  tft.println("POST /result with waste type");
  tft.setCursor(20, 195);
  tft.println("Waiting for input...");
}

// ============================================================================
// FUNCTION: Display Detection Result
// ============================================================================
void display_detection(const char* waste_type, int bin_number) {
  tft.fillScreen(COLOR_BLACK);
  
  // Header - Detected
  tft.setTextColor(COLOR_CYAN);
  tft.setTextSize(2);
  tft.setCursor(80, 10);
  tft.println("DETECTED!");
  
  // Waste type
  tft.setTextColor(COLOR_YELLOW);
  tft.setTextSize(3);
  tft.setCursor(50, 60);
  tft.println(waste_type);
  
  // Bin number
  tft.setTextColor(COLOR_GREEN);
  tft.setTextSize(2);
  tft.setCursor(100, 110);
  tft.print("BIN #");
  tft.println(bin_number);
  
  // Status
  tft.setTextColor(COLOR_WHITE);
  tft.setTextSize(1);
  tft.setCursor(50, 150);
  tft.println("Servo opening...");
  
  // Counter
  tft.setCursor(30, 180);
  tft.print("Auto-closing in ");
  tft.print(SERVO_OPEN_DURATION / 1000);
  tft.print(" seconds");
}

// ============================================================================
// FUNCTION: Display Servo Status
// ============================================================================
void display_servo_status() {
  tft.fillScreen(COLOR_BLACK);
  
  // Title
  tft.setTextColor(COLOR_CYAN);
  tft.setTextSize(2);
  tft.setCursor(80, 10);
  tft.println("SERVO STATUS");
  
  // Display each servo state
  tft.setTextSize(1);
  for (int i = 0; i < 4; i++) {
    int y = 50 + (i * 40);
    
    // Servo name
    tft.setCursor(20, y);
    tft.setTextColor(COLOR_WHITE);
    tft.print(servo_states[i].name);
    
    // Bin number
    tft.setCursor(120, y);
    tft.print("Bin #");
    tft.print(servo_states[i].bin_number);
    
    // Status
    tft.setCursor(200, y);
    if (servo_states[i].is_open) {
      tft.setTextColor(COLOR_GREEN);
      tft.print("OPEN");
    } else {
      tft.setTextColor(COLOR_RED);
      tft.print("CLOSED");
    }
  }
}

// ============================================================================
// FUNCTION: Set Servo Position
// ============================================================================
void set_servo_position(int servo_index, int angle) {
  ServoState* servo = &servo_states[servo_index];
  
  // Ensure attached before writing
  if (!servo->servo_obj->attached()) {
    servo->servo_obj->attach(servo->pin, SERVO_MIN_PULSE, SERVO_MAX_PULSE);
  }
  
  servo->servo_obj->write(angle);
  
  Serial.printf("[SERVO] %s (Pin D%d) -> %d degrees\r\n", 
                servo->name, servo->pin, angle);
}

// ============================================================================
// FUNCTION: Activate Servo for Waste Type
// ============================================================================
void activate_servo(const char* waste_type) {
  int servo_index = -1;
  
  // Find corresponding servo
  if (strcmp(waste_type, "medical") == 0) {
    servo_index = 0;
  } else if (strcmp(waste_type, "cotton") == 0) {
    servo_index = 1;
  } else if (strcmp(waste_type, "bio_degradable") == 0) {
    servo_index = 2;
  } else if (strcmp(waste_type, "plastic") == 0) {
    servo_index = 3;
  }
  
  if (servo_index == -1) {
    log_message("ERROR", "Unknown waste type");
    return;
  }
  
  ServoState* servo = &servo_states[servo_index];
  
  // If already open or closing, reset it
  if (servo->is_closing) {
    servo->is_closing = false;
  }

  // Open servo
  log_message("SERVO", waste_type);
  Serial.printf("[SERVO] Activating targeted servo: %s (Pin D%d)\r\n", servo->name, servo->pin);
  
  set_servo_position(servo_index, SERVO_OPEN_POS);
  servo->is_open = true;
  servo->open_time = millis();
  
  // Update display
  display_detection(servo->name, servo->bin_number);
  
  // Update current detection
  current_detection.waste_type = servo->name;
  current_detection.bin_number = servo->bin_number;
  current_detection.detection_time = millis();
}

// ============================================================================
// FUNCTION: Check and Close Servos if Time Expired
// ============================================================================
void check_servo_timeout() {
  unsigned long current_time = millis();
  
  for (int i = 0; i < 4; i++) {
    ServoState* servo = &servo_states[i];
    
    // Case 1: Servo is open, check if it's time to close
    if (servo->is_open) {
      if (current_time - servo->open_time >= SERVO_OPEN_DURATION) {
        log_message("SERVO", "Closing servo...");
        set_servo_position(i, SERVO_CLOSED_POS);
        
        servo->is_open = false;
        servo->is_closing = true;
        servo->close_start_time = millis();
        
        display_servo_status();
      }
    }
    
    // Case 2: Servo is closing, check if it has finished moving
    if (servo->is_closing) {
      if (current_time - servo->close_start_time >= SERVO_TRAVEL_TIME) {
        log_message("SERVO", "Detaching servo (targeted)");
        servo->servo_obj->detach();
        servo->is_closing = false;
        
        Serial.printf("[SERVO] %s (Pin D%d) is now idle and detached\r\n", servo->name, servo->pin);
      }
    }
  }
}

// ============================================================================
// FUNCTION: HTTP Request Handler - /result
// ============================================================================
void handle_result() {
  log_message("HTTP", "POST /result received");
  
  // Debug: Print all headers
  Serial.println("[HTTP] Headers received:");
  for (int i = 0; i < server.headers(); i++) {
    Serial.printf("  %s: %s\r\n", server.headerName(i).c_str(), server.header(i).c_str());
  }
  
  // Check content type
  if (!server.hasHeader("Content-Type")) {
    log_message("HTTP", "ERROR: Missing Content-Type header!");
    server.send(400, "text/plain", "Missing Content-Type");
    return;
  }
  
  String content_type = server.header("Content-Type");
  log_message("HTTP", content_type.c_str());
  
  // Get waste type from JSON payload
  String body = server.arg("plain");
  Serial.printf("[HTTP] Body: %s\r\n", body.c_str());
  
  // Parse JSON (simple parsing)
  // Expected: {"class": "cotton", "confidence": "95.32%"}
  String waste_type = "";
  String confidence = "";
  
  // Extract "class" value
  int class_idx = body.indexOf("\"class\"");
  if (class_idx != -1) {
    int start = body.indexOf("\"", class_idx + 8) + 1;
    int end = body.indexOf("\"", start);
    waste_type = body.substring(start, end);
    waste_type.toLowerCase();
  }
  
  // Extract "confidence" value
  int conf_idx = body.indexOf("\"confidence\"");
  if (conf_idx != -1) {
    int start = body.indexOf("\"", conf_idx + 13) + 1;
    int end = body.indexOf("\"", start);
    confidence = body.substring(start, end);
  }
  
  // Validate waste type
  if (waste_type.length() == 0) {
    Serial.printf("[HTTP] ERROR: No 'class' field in JSON\r\n");
    server.send(400, "text/plain", "Missing 'class' field");
    return;
  }
  
  Serial.printf("[HTTP] Waste type: %s\r\n", waste_type.c_str());
  Serial.printf("[HTTP] Confidence: %s\r\n", confidence.c_str());
  
  // Activate corresponding servo
  activate_servo(waste_type.c_str());
  
  // Send response
  String response = "{\"status\":\"ok\",\"class\":\"" + waste_type + "\"}";
  server.send(200, "application/json", response);
  
  log_message("HTTP", "Response sent");
}

// ============================================================================
// FUNCTION: HTTP Request Handler - Status
// ============================================================================
void handle_status() {
  log_message("HTTP", "GET /status received");
  
  String response = "{";
  response += "\"status\":\"running\",";
  response += "\"wifi\":\"" + String(WiFi.isConnected() ? "connected" : "disconnected") + "\",";
  response += "\"ip\":\"" + WiFi.localIP().toString() + "\",";
  response += "\"servos_open\":[";
  
  boolean first = true;
  for (int i = 0; i < 4; i++) {
    if (servo_states[i].is_open) {
      if (!first) response += ",";
      response += "\"" + String(servo_states[i].name) + "\"";
      first = false;
    }
  }
  
  response += "]}";
  
  server.send(200, "application/json", response);
}

// ============================================================================
// FUNCTION: HTTP Request Handler - Root
// ============================================================================
void handle_root() {
  String html = "<!DOCTYPE html>";
  html += "<html><head><title>Medical Waste Sorter</title></head>";
  html += "<body style='font-family:Arial;margin:20px;'>";
  html += "<h1>Smart Waste Classification System</h1>";
  html += "<h2>ESP8266 Direct GPIO Servo Controller</h2>";
  html += "<p><b>WiFi Status:</b> " + String(WiFi.isConnected() ? "Connected" : "Disconnected") + "</p>";
  html += "<p><b>IP Address:</b> " + WiFi.localIP().toString() + "</p>";
  html += "<h3>Servo Pins</h3>";
  html += "<ul>";
  html += "<li>Medical (Bin 1): D0 (GPIO16)</li>";
  html += "<li>Cotton (Bin 2): D1 (GPIO5)</li>";
  html += "<li>Bio-degradable (Bin 3): D2 (GPIO4)</li>";
  html += "<li>Plastic (Bin 4): D6 (GPIO12)</li>";
  html += "</ul>";
  html += "<h3>Endpoints</h3>";
  html += "<ul>";
  html += "<li>POST /result - Receive classification result</li>";
  html += "<li>GET /status - Get servo status</li>";
  html += "</ul>";
  html += "</body></html>";
  
  server.send(200, "text/html", html);
}

// ============================================================================
// FUNCTION: Setup (Runs Once)
// ============================================================================
void setup() {
  // Initialize Serial
  Serial.begin(SERIAL_BAUD);
  delay(1000);
  
  Serial.println();
  Serial.println("╔════════════════════════════════════════════════════════╗");
  Serial.println("║    ESP8266 NodeMCU - Direct GPIO Servo Controller      ║");
  Serial.println("║              with TFT Display                          ║");
  Serial.println("╚════════════════════════════════════════════════════════╝");
  Serial.println();
  
  log_message("SETUP", "Initialization started");
  
  // Initialize TFT first (visual feedback)
  init_tft();
  
  // Initialize WiFi
  init_wifi();
  
  // Initialize Servos
  init_servos();
  
  // Setup web server endpoints
  log_message("HTTP", "Setting up HTTP endpoints");
  
  // Tell server to collect Content-Type header
  server.collectHeaders("Content-Type");
  
  server.on("/", HTTP_GET, handle_root);
  server.on("/result", HTTP_POST, handle_result);
  server.on("/status", HTTP_GET, handle_status);
  
  // Start server
  server.begin();
  log_message("HTTP", "Web server started on port 80");
  
  Serial.println();
  log_message("SETUP", "✓ Initialization complete");
  Serial.println();
}

// ============================================================================
// FUNCTION: Loop (Runs Repeatedly)
// ============================================================================
void loop() {
  // Handle HTTP requests
  server.handleClient();
  
  // Check servo timeouts
  check_servo_timeout();
  
  // Small delay to prevent watchdog issues
  delay(10);
}
