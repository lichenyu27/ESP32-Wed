# -*- coding: utf-8 -*-
"""
ESP32 / ESP32-C3 端示例（MicroPython）
=====================================

适配芯片：ESP32、ESP32-C3、C6、C2、S2、S3（自动识别，不用改代码）

用法：
1. 把 esp32web.py、board_pins.py、本文件一起拷到板子上（Thonny / mpremote 都行）
2. 改下面的 WIFI_SSID / WIFI_PASSWORD
3. 把本文件改名为 main.py，上电自动运行
4. 串口会打印芯片型号和分配到的 IP，例如 192.168.4.1
5. 浏览器打开网页控制台，按钮地址填 http://192.168.4.1:8080/cmd

接线（三块板子都用同一组脚，换板不用改线）：
    LED      -> GPIO4
    蜂鸣器   -> GPIO5
    触摸     -> GPIO6
        ESP32 / S2 / S3：GPIO6 接金属片/导线即可，用内置电容触摸
        ESP32-C3 / C6 / C2：没有内置触摸，GPIO6 必须接 TTP223 等数字触摸模块

C3 的三个坑（详见 board_pins.py 里的 notes）：
    * 板载 RGB 在 GPIO8，是 WS2812，不能当普通 LED 用
    * GPIO2/8/9 是 strapping 脚，上电电平影响启动模式，别接负载
    * 只有 2.4GHz WiFi，5G 热点连不上
"""

import time

import board_pins as board
import esp32web

try:
    import network
except ImportError:          # 在电脑上跑这个文件时走这里（方便先调试逻辑）
    network = None

try:
    from machine import Pin
except ImportError:
    Pin = None

# ------------------------- 配置区 -------------------------
WIFI_SSID = "your-wifi"
WIFI_PASSWORD = "your-password"
PORT = 8080
DEVICE_NAME = "esp32-led"

CFG = board.CFG                 # 当前芯片档案（自动识别）
LED_PIN = CFG["led"]            # 想换脚就改这里
BUZZER_PIN = CFG["buzzer"]
TOUCH_PIN = CFG["touch"]

TOUCH_ACTIVE_HIGH = True        # TTP223 默认高有效；模块是低有效就改 False
TOUCH_THRESHOLD = 400           # 内置电容触摸的判定阈值（数值越小越灵敏）

# ------------------------- 硬件初始化 -------------------------
led = Pin(LED_PIN, Pin.OUT) if Pin else None
buzzer = Pin(BUZZER_PIN, Pin.OUT) if Pin else None

if led:
    led.value(0)
if buzzer:
    buzzer.value(0)

touch_pad = None        # 内置电容触摸（ESP32 / S2 / S3）
touch_pin = None        # 数字触摸模块（C3 / C6 / C2，或外接 TTP223）
touch_count = 0
touch_last = 0

if Pin and CFG["has_touch"]:
    try:
        from machine import TouchPad
        touch_pad = TouchPad(Pin(TOUCH_PIN))
    except Exception as e:                      # 固件没编触摸，或脚不支持
        print("[touch] 内置触摸不可用（%s），改用数字模式" % e)
        CFG["has_touch"] = False

if Pin and not CFG["has_touch"]:
    try:
        touch_pin = Pin(TOUCH_PIN, Pin.IN)
    except Exception as e:
        print("[touch] GPIO%d 不可用：%s" % (TOUCH_PIN, e))


def beep(times=1, delay_ms=90):
    """哔一声（阻塞式，演示用）。"""
    if not buzzer:
        print("[demo] beep x%d" % times)
        return
    for _ in range(times):
        buzzer.value(1)
        time.sleep(delay_ms / 1000)
        buzzer.value(0)
        time.sleep(delay_ms / 1000)


def touch_pressed():
    """当前是否被触摸：有内置触摸读电容值，没有就读数字电平。"""
    if touch_pad is not None:
        try:
            return touch_pad.read() < TOUCH_THRESHOLD
        except Exception:
            return False
    if touch_pin is not None:
        try:
            v = touch_pin.value()
            return (v == 1) if TOUCH_ACTIVE_HIGH else (v == 0)
        except Exception:
            return False
    return False


def poll_touch():
    """主循环里轮询触摸，只在"按下那一刻"触发一次。"""
    global touch_count, touch_last
    if touch_pad is None and touch_pin is None:
        return
    now = 1 if touch_pressed() else 0
    if now == 1 and touch_last == 0:            # 上升沿
        touch_count += 1
        print("[touch] 第 %d 次触摸（%s）" % (touch_count, CFG["name"]))
        if led:
            led.value(0 if led.value() else 1)  # 触摸切换 LED
        beep(1, 60)
    touch_last = now


# ------------------------- 指令处理 -------------------------
def on_message(m):
    """网页按钮 / 其他设备发来消息时被调用。

    m 的结构：
        {"msg": "on", "method": "POST", "path": "/cmd",
         "query": {...}, "body": "on", "addr": "192.168.1.23", "time": 123.4}
    """
    cmd = (m["msg"] or "").strip().lower()
    print("[cmd] %-16s %s" % (m["addr"], cmd))

    if cmd in ("on", "1", "open", "开", "开灯"):
        if led:
            led.value(1)
        beep(1)
        return "led on"

    if cmd in ("off", "0", "close", "关", "关灯"):
        if led:
            led.value(0)
        return "led off"

    if cmd in ("toggle", "switch"):
        if led:
            led.value(0 if led.value() else 1)
        beep(2)
        return "toggled"

    if cmd in ("beep", "buzz", "响"):
        beep(3)
        return "beeped"

    if cmd in ("status", "状态"):
        return "led=%s touch=%d chip=%s" % (
            led.value() if led else "n/a", touch_count, CFG["chip"])

    print("[cmd] 未知指令:", cmd)
    return "unknown: %s" % cmd


# ------------------------- 联网 -------------------------
def connect_wifi(timeout=20):
    if not network:
        print("[wifi] 非 MicroPython 环境，跳过联网")
        return None
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("[wifi] 连接", WIFI_SSID, "…（C3 只支持 2.4GHz）")
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        start = time.time()
        while not wlan.isconnected():
            if time.time() - start > timeout:
                print("[wifi] 连接超时，请检查账号密码 / 是不是 5G 热点")
                return wlan
            time.sleep(0.5)
    print("[wifi] 已连接，IP =", wlan.ifconfig()[0])
    return wlan


# ------------------------- 主流程 -------------------------
def main():
    print("[boot]", board.summary())
    for n in CFG["notes"]:
        print("  ·", n)

    connect_wifi()

    # 1. 启动 IP 地址（开服务、绑端口）
    srv = esp32web.start(port=PORT, name=DEVICE_NAME, debug=True)

    # 2. 注册一个自定义路由：GET /led?value=1
    def led_route(req):
        v = req["query"].get("value", "1")
        if led:
            led.value(1 if v in ("1", "on", "true") else 0)
        return {"ok": True, "led": led.value() if led else None}

    srv.on("/led", led_route)

    # 3. 注册消息回调（不阻塞；板子上要在 while 里自己 poll）
    srv.on_message(on_message)

    # 4. 主循环：处理请求 + 轮询触摸
    if getattr(srv, "_thread", None) is not None:
        # 电脑上跑：后台线程已经在 poll，这里只轮询触摸
        while True:
            poll_touch()
            time.sleep(0.05)
    else:
        # 板子上跑：单线程，poll 一次处理一个请求（最多等 50ms）
        while True:
            srv.poll(0.05)
            poll_touch()


if __name__ == "__main__":
    main()
