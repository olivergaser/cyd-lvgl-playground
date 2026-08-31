import network
import time


def connect(ssid, password, timeout_s=20):
    sta = network.WLAN(network.STA_IF)
    sta.active(True)

    if not sta.isconnected():
        print(f"[wifi] connecting to {ssid} ...")
        sta.connect(ssid, password)

        start = time.ticks_ms()
        while not sta.isconnected():
            if time.ticks_diff(time.ticks_ms(), start) > timeout_s * 1000:
                raise RuntimeError("WiFi connection timed out")
            time.sleep_ms(200)

    print("[wifi] connected, ip =", sta.ifconfig()[0])
    return sta
