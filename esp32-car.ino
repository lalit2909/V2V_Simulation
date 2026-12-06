#include <WiFi.h>
#include <HTTPClient.h>

// Change these four values for your Wi-Fi and computer running server.py.
const char* WIFI_NAME = "jarvis";
const char* WIFI_PASSWORD = "jarvis123";
const char* HUB_URL = "http://10.89.178.134:8000/api/messages";
const int CAR_ID = 1;                 // Give every ESP32 car a unique number: 1–10.

// Optional physical button: one side to GPIO 4, the other to GND.
const int SEND_BUTTON = 4;

void connectWiFi() {
  WiFi.begin(WIFI_NAME, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) delay(300);
}

// targetsJson is either "\"all\"" or an array such as "[2,5,8]".
void sendMessage(const char* text, const char* targetsJson = "\"all\"") {
  if (WiFi.status() != WL_CONNECTED) connectWiFi();
  HTTPClient http;
  http.begin(HUB_URL);
  http.addHeader("Content-Type", "application/json");
  String payload = "{\"sender\":" + String(CAR_ID) +
                   ",\"targets\":" + targetsJson +
                   ",\"text\":\"" + text + "\",\"source\":\"ESP32\"}";
  int code = http.POST(payload);
  Serial.printf("Message result: %d\n", code);
  http.end();
}

void pollIncomingMessage() {
  if (WiFi.status() != WL_CONNECTED) return;
  HTTPClient http;
  String inboxUrl = String(HUB_URL);
  inboxUrl.replace("/api/messages", "/api/cars/" + String(CAR_ID) + "/next");
  http.begin(inboxUrl);
  int code = http.GET();
  if (code == 200) {
    String received = http.getString();
    Serial.println("Received message: " + received);
    // Put your car action here: stop, slow down, light an LED, etc.
  }
  http.end();
}

void setup() {
  Serial.begin(115200);
  pinMode(SEND_BUTTON, INPUT_PULLUP);
  connectWiFi();
}

void loop() {
  static int previous = HIGH;
  static unsigned long lastPoll = 0;
  int current = digitalRead(SEND_BUTTON);
  if (previous == HIGH && current == LOW) {
    sendMessage("Help requested");   // Sends to every other car.
    delay(250);                       // Basic button debounce.
  }
  previous = current;
  if (millis() - lastPoll > 500) {
    pollIncomingMessage();
    lastPoll = millis();
  }
}
