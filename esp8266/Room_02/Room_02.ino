#include <ESP8266WiFi.h>
#include <ESP8266HTTPClient.h>
#include <SPI.h>
#include <MFRC522.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

const char* WIFI_SSID = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

const char* SERVER_URL = "http://192.168.1.100:5000/api/scan";

#define SS_PIN  D8
#define RST_PIN D3

MFRC522 rfid(SS_PIN, RST_PIN);

LiquidCrystal_I2C lcd(0x27, 16, 2);

String ROOM_ID = "ROOM_02";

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
    showMessage("WiFi ERROR", "Check Network");
    return;
  }

  WiFiClient client;
  HTTPClient http;

  http.setTimeout(5000);
  http.setConnectTimeout(5000);

  if (!http.begin(client, SERVER_URL))
  {
    showMessage("CONNECT FAIL", "Check URL");
    return;
  }

  http.addHeader("Content-Type", "application/json");

  String json = "{";
  json += "\"room_id\":\"" + ROOM_ID + "\",";
  json += "\"uid\":\"" + uid + "\"";
  json += "}";

  int httpCode = http.POST(json);

  if (httpCode > 0)
  {
    String response = http.getString();
    Serial.println(response);
    showMessage("RFID RESULT", response);
  }
  else
  {
    Serial.println("Error: " + http.errorToString(httpCode));
    showMessage("SERVER ERROR", "Try Again");
  }

  http.end();
}

void setup()
{
  Serial.begin(115200);

  lcd.init();
  lcd.backlight();

  showMessage("ROOM 02", "Connecting...");

  SPI.begin();

  rfid.PCD_Init();

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  while (WiFi.status() != WL_CONNECTED)
  {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("WiFi Connected");
  Serial.println(WiFi.localIP());

  showMessage("ROOM 02", "SCAN CARD");
}

void loop()
{
  if (!rfid.PICC_IsNewCardPresent())
    return;

  if (!rfid.PICC_ReadCardSerial())
    return;

  String uid = getUID();

  Serial.print("UID: ");
  Serial.println(uid);

  sendRFID(uid);

  rfid.PICC_HaltA();
  rfid.PCD_StopCrypto1();

  delay(2000);

  showMessage("ROOM 02", "SCAN CARD");
}