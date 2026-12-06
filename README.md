# ESP32 car message network

1. Connect the computer and every ESP32 to the same Wi-Fi network.
2. Start the hub: `python3 server.py`
3. Find the computer's LAN IPv4 address and set `HUB_URL` in `esp32-car.ino` to `http://COMPUTER_IP:8000/api/messages`.
4. Set Wi-Fi credentials and a unique `CAR_ID` (1–10) in each ESP32 sketch, then upload it.
5. On the computer, open `http://localhost:8000`. The dashboard lets you send messages manually. Pressing the ESP32 button sends a message from that car.

The ESP32 uses HTTP over Wi-Fi. Every car polls its own inbox every half second, so it receives messages addressed to it. `targets` can be `"all"` (the default) or specific IDs. To target cars 2, 5, and 8, replace the final line in `loop()` with:

```cpp
sendMessage("Road alert", "[2,5,8]");
```

When a car receives a message, the sketch prints it in the Serial Monitor. Add your own vehicle action inside `pollIncomingMessage()`.
