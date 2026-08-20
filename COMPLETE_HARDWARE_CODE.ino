#include <ESP8266WiFi.h>
#include <ESP8266HTTPClient.h>
#include <SPI.h>
#include <MFRC522.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <ArduinoJson.h>

// =========================================================
// WIFI CONFIGURATION
// =========================================================
const char* WIFI_SSID = "DJ_WIFI";           // Change to your WiFi name
const char* WIFI_PASSWORD = "Jemo2005";      // Change to your WiFi password
const char* SERVER_URL = "http://10.109.241.164:5000/api/scan";

// =========================================================
// PIN CONFIGURATION
// =========================================================
#define SS_PIN  D8   // SDA pin for RFID
#define RST_PIN D3   // RST pin for RFID

// =========================================================
// DEVICE INITIALIZATION
// =========================================================
MFRC522 rfid(SS_PIN, RST_PIN);
LiquidCrystal_I2C lcd(0x27, 16, 2);  // 0x27 is I2C address, 16x2 LCD

String ROOM_ID = "ROOM_01";           // Change room number for each ESP8266

// =========================================================
// WIFI CONNECTION
// =========================================================
void connectToWiFi() {
  Serial.println("\n\n");
  Serial.println("==============================");
  Serial.println("CONNECTING TO WIFI");
  Serial.println("==============================");
  
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int attempt = 0;
  while (WiFi.status() != WL_CONNECTED && attempt < 20) {
    delay(500);
    Serial.print(".");
    attempt++;
  }

  Serial.println();
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWiFi Connected");
    Serial.print("ESP IP: ");
    Serial.println(WiFi.localIP());
    Serial.print("Gateway: ");
    Serial.println(WiFi.gatewayIP());
    Serial.print("Subnet: ");
    Serial.println(WiFi.subnetMask());
    Serial.print("RSSI: ");
    Serial.println(WiFi.RSSI());

    Serial.println("\n==============================");
    Serial.println("WIFI INFORMATION");
    Serial.println("==============================");
    Serial.print("SSID: ");
    Serial.println(WIFI_SSID);
    Serial.print("ESP IP: ");
    Serial.println(WiFi.localIP());
    Serial.print("Gateway: ");
    Serial.println(WiFi.gatewayIP());
    Serial.print("Subnet: ");
    Serial.println(WiFi.subnetMask());
    Serial.print("RSSI: ");
    Serial.println(WiFi.RSSI());
    Serial.print("Server: ");
    Serial.println(SERVER_URL);
    Serial.println("==============================");
  } else {
    Serial.println("\nFailed to connect to WiFi");
    showMessage("WiFi FAILED", "Check SSID/PSW");
  }
}

// =========================================================
// LCD DISPLAY FUNCTIONS
// =========================================================
void showMessage(String line1, String line2) {
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print(line1.substring(0, 16));

  lcd.setCursor(0, 1);
  lcd.print(line2.substring(0, 16));
}

// =========================================================
// GET RFID UID
// =========================================================
String getUID() {
  String uid = "";

  for (byte i = 0; i < rfid.uid.size; i++) {
    if (rfid.uid.uidByte[i] < 0x10)
      uid += "0";

    uid += String(rfid.uid.uidByte[i], HEX);
  }

  uid.toUpperCase();
  return uid;
}

// =========================================================
// SEND RFID TO SERVER
// =========================================================
void sendRFID(String uid) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi not connected");
    showMessage("WiFi ERROR", "Reconnecting...");
    connectToWiFi();
    return;
  }

  Serial.println();
  Serial.println("==============================");
  Serial.print("Room: ");
  Serial.println(ROOM_ID);
  Serial.print("RFID UID: ");
  Serial.println(uid);
  Serial.println();
  Serial.println("Sending to server...");
  Serial.print("URL: ");
  Serial.println(SERVER_URL);
  Serial.println("Connecting to Flask...");

  WiFiClient client;
  HTTPClient http;

  // Set timeouts
  http.setTimeout(5000);
  http.setConnectTimeout(5000);

  // Begin connection
  if (!http.begin(client, SERVER_URL)) {
    Serial.println("Failed to begin HTTP connection");
    showMessage("CONNECT FAIL", "Check URL");
    return;
  }

  http.addHeader("Content-Type", "application/json");

  // Create JSON payload
  StaticJsonDocument<200> doc;
  doc["room_id"] = ROOM_ID;
  doc["uid"] = uid;

  String jsonString;
  serializeJson(doc, jsonString);

  Serial.print("JSON: ");
  Serial.println(jsonString);

  // Send POST request
  int httpCode = http.POST(jsonString);

  Serial.print("HTTP Code: ");
  Serial.println(httpCode);

  if (httpCode > 0) {
    if (httpCode == HTTP_CODE_OK || httpCode == HTTP_CODE_CREATED) {
      String response = http.getString();
      Serial.println("Server response: ");
      Serial.println(response);

      // Parse response
      StaticJsonDocument<500> responseDoc;
      DeserializationError error = deserializeJson(responseDoc, response);

      if (!error) {
        String message = responseDoc["message"];
        String name = responseDoc["name"];
        String status = responseDoc["status"];

        Serial.print("Name: ");
        Serial.println(name);
        Serial.print("Status: ");
        Serial.println(status);

        showMessage(name.substring(0, 16), status);
      } else {
        showMessage("RFID RESULT", response.substring(0, 16));
      }
    } else {
      String response = http.getString();
      Serial.print("Error response: ");
      Serial.println(response);
      showMessage("SERVER ERROR", "Code: " + String(httpCode));
    }
  } else {
    String error = http.errorToString(httpCode);
    Serial.println("HTTP request failed");
    Serial.println("Error: " + error);
    showMessage("SERVER ERROR", "Try Again");
  }

  http.end();

  Serial.println("==============================");
  Serial.println();
}

// =========================================================
// SETUP
// =========================================================
void setup() {
  Serial.begin(115200);
  delay(100);

  Serial.println("\n\n");
  Serial.println("==============================");
  Serial.println("RFID CAMPUS CONNECT");
  Serial.println("==============================");
  Serial.print("Room: ");
  Serial.println(ROOM_ID);
  Serial.println("Initializing...");
  Serial.println("==============================");

  // LCD Setup
  lcd.init();
  lcd.backlight();
  showMessage("RFID SYSTEM", "Starting...");

  // RFID Setup
  SPI.begin();
  rfid.PCD_Init();

  // WiFi Setup
  connectToWiFi();

  delay(2000);
  showMessage("SYSTEM READY", "Waiting...");

  Serial.println();
  Serial.println("==============================");
  Serial.println("SYSTEM READY");
  Serial.print("Room: ");
  Serial.println(ROOM_ID);
  Serial.println("Waiting for RFID...");
  Serial.println("==============================");
}

// =========================================================
// MAIN LOOP
// =========================================================
void loop() {
  // Check WiFi connection every 10 seconds
  static unsigned long lastWiFiCheck = 0;
  if (millis() - lastWiFiCheck > 10000) {
    lastWiFiCheck = millis();
    if (WiFi.status() != WL_CONNECTED) {
      Serial.println("WiFi disconnected! Reconnecting...");
      connectToWiFi();
    }
  }

  // Look for RFID card
  if (!rfid.PICC_IsNewCardPresent()) {
    return;
  }

  if (!rfid.PICC_ReadCardSerial()) {
    return;
  }

  String uid = getUID();
  Serial.println("Card detected: " + uid);

  sendRFID(uid);

  // Halt and release the card
  rfid.PICC_HaltA();
  rfid.PCD_StopCrypto1();

  delay(1000);  // Prevent duplicate reads
}
