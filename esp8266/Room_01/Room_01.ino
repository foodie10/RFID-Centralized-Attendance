#include <ESP8266WiFi.h>
#include <ESP8266HTTPClient.h>
#include <SPI.h>
#include <MFRC522.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// =========================================================
// YOUR CURRENT WIFI SETTINGS
// =========================================================
const char* WIFI_SSID = "DJ_WIFI";       // <-- replace with your real Wi‑Fi name
const char* WIFI_PASSWORD = "Jemo2005"; // <-- replace with your real Wi‑Fi password

// Your PC/server IP is 10.109.241.164
const char* SERVER_URL = "http://10.109.241.164:5000/api/scan";

#define SS_PIN  D8
#define RST_PIN D3

MFRC522 rfid(SS_PIN, RST_PIN);
LiquidCrystal_I2C lcd(0x27, 16, 2);

String ROOM_ID = "ROOM_01";

void showMessage(String line1, String line2)
{
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print(line1.substring(0, 16));

  lcd.setCursor(0, 1);
  lcd.print(line2.substring(0, 16));
}

String getUID()
{
  String uid = "";

  for (byte i = 0; i < rfid.uid.size; i++)
  {
    if (rfid.uid.uidByte[i] < 0x10)
      uid += "0";

    uid += String(rfid.uid.uidByte[i], HEX);
  }

  uid.toUpperCase();
  return uid;
}

void sendRFID(String uid)
{
  if (WiFi.status() != WL_CONNECTED)
  {
    Serial.println("WiFi not connected");
    showMessage("WiFi ERROR", "Check Network");
    return;
  }

  Serial.println();
  Serial.println("Sending to server...");
  Serial.println("URL: " + String(SERVER_URL));
  Serial.println("Connecting to Flask...");

  WiFiClient client;
  HTTPClient http;

  // Set timeout to 5 seconds
  http.setTimeout(5000);
  http.setConnectTimeout(5000);

  if (!http.begin(client, SERVER_URL))
  {
    Serial.println("Failed to begin HTTP connection");
    showMessage("CONNECT FAIL", "Check URL");
    return;
  }

  http.addHeader("Content-Type", "application/json");

  String json = "{";
  json += "\"room_id\":\"" + ROOM_ID + "\",";
  json += "\"uid\":\"" + uid + "\"";
  json += "}";

  Serial.println("JSON: " + json);

  int httpCode = http.POST(json);

  Serial.print("HTTP Code: ");
  Serial.println(httpCode);

  if (httpCode > 0)
  {
    if (httpCode == HTTP_CODE_OK || httpCode == HTTP_CODE_CREATED)
    {
      String response = http.getString();
      Serial.println("Server response: " + response);
      showMessage("RFID RESULT", response.substring(0, 16));
    }
    else
    {
      String response = http.getString();
      Serial.print("Error response: ");
      Serial.println(response);
      showMessage("SERVER ERROR", "Code: " + String(httpCode));
    }
  }
  else
  {
    String error = http.errorToString(httpCode);
    Serial.println("HTTP request failed");
    Serial.println("Error: " + error);
    showMessage("SERVER ERROR", "Try Again");
  }

  http.end();
}

void setup()
{
  Serial.begin(115200);

  lcd.init();
  lcd.backlight();

  showMessage("ROOM 01", "Connecting...");

  SPI.begin();
  rfid.PCD_Init();

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED)
  {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("WiFi Connected");
  Serial.println(WiFi.localIP());

  showMessage("ROOM 01", "SCAN CARD");
}

void loop()
{
  if (!rfid.PICC_IsNewCardPresent())
    return;

  if (!rfid.PICC_ReadCardSerial())
    return;

  String uid = getUID();

  Serial.print("RFID UID: ");
  Serial.println(uid);

  sendRFID(uid);

  rfid.PICC_HaltA();
  rfid.PCD_StopCrypto1();

  delay(2000);

  showMessage("ROOM 01", "SCAN CARD");
}