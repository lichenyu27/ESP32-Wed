# -*- coding: utf-8 -*-
"""板型档案：一份代码适配 ESP32 / ESP32-C3 / C6 / C2 / S2 / S3。

为什么需要它
------------
ESP32-C3 是 RISC-V 单核，引脚和外设跟经典 ESP32 差得不少：

* **没有电容触摸**：`machine.TouchPad` 不存在，GPIO6 只能接 TTP223 这类数字触摸模块
* **GPIO 少**：可用 0~10 和 18~21，11~17 被 SPI Flash 占了，18/19 还是 USB
* **板载灯是 WS2812**（DevKitM-1 接 GPIO8），不能当普通 LED 用
* **只有 2.4GHz WiFi**，5G 热点连不上

用法
----
    import board_pins as board
    cfg = board.profile()                 # 自动识别当前芯片
    cfg["name"], cfg["led"], cfg["buzzer"], cfg["touch"], cfg["has_touch"]

不接硬件也想看某块芯片的档案：

    board.profile("c3")
"""

try:
    import os
except ImportError:          # 极少数精简固件没有 os
    os = None


def machine_name():
    """芯片型号字符串，例如 'ESP32C3 module with ESP32C3'。"""
    if os is None:
        return ""
    try:
        return os.uname().machine or ""
    except Exception:
        return ""


def chip_of(name=None):
    """把型号字符串归一成短代号：esp32 / c3 / c6 / c2 / s3 / s2。"""
    n = (machine_name() if name is None else name).upper()
    if "C6" in n:
        return "c6"
    if "C3" in n:
        return "c3"
    if "C2" in n:
        return "c2"
    if "S3" in n:
        return "s3"
    if "S2" in n:
        return "s2"
    return "esp32"


# ---------------------------------------------------------------------------
# 档案表
#   led/buzzer/touch 只是"默认建议脚"，接线不一样就改 profile() 的返回值或
#   直接改示例顶部的三个常量。三块板子都用 4/5/6，是为了让你换板不用改线。
# ---------------------------------------------------------------------------
_PROFILES = {
    "esp32": {
        "chip": "esp32",
        "name": "ESP32",
        "led": 4,
        "buzzer": 5,
        "touch": 6,
        "has_touch": True,
        "adc": "32~39（ADC1）、0~4/12~15（ADC2，WiFi 开启时不可用）",
        "reserved": "6~11（SPI Flash）",
        "notes": [
            "有内置电容触摸：GPIO6 直接接金属片或导线即可，代码用 TouchPad",
        ],
    },
    "c3": {
        "chip": "c3",
        "name": "ESP32-C3",
        "led": 4,
        "buzzer": 5,
        "touch": 6,
        "has_touch": False,
        "adc": "0~4（ADC1，可用）、5（ADC2，WiFi 开启时不可用）",
        "reserved": "11~17（SPI Flash）、18/19（USB D-/D+）、20/21（UART0）",
        "notes": [
            "没有内置电容触摸：GPIO6 要接 TTP223 之类的数字触摸模块，代码自动走数字轮询",
            "GPIO2 / 8 / 9 是 strapping 脚，上电电平影响启动模式，别用来驱动负载",
            "板载 RGB（DevKitM-1）在 GPIO8，是 WS2812，要 neopixel 驱动，不能当普通 LED",
            "只有 2.4GHz WiFi，5G 热点连不上",
            "单核 160MHz、400KB SRAM（MicroPython 实际可用堆约 100~200KB），跑这个服务够用，别开大缓冲",
        ],
    },
    "c6": {
        "chip": "c6",
        "name": "ESP32-C6",
        "led": 4,
        "buzzer": 5,
        "touch": 6,
        "has_touch": False,
        "adc": "0~6（ADC1，WiFi 开启时可用）",
        "reserved": "以开发板原理图为准（部分脚接 Flash / USB）",
        "notes": [
            "没有电容触摸，触摸模块请接数字输出型（TTP223 等）",
            "支持 WiFi 6 + 2.4GHz，仍不支持 5GHz",
        ],
    },
    "c2": {
        "chip": "c2",
        "name": "ESP32-C2",
        "led": 4,
        "buzzer": 5,
        "touch": 6,
        "has_touch": False,
        "adc": "0~4（WiFi 开启时可用）",
        "reserved": "以开发板原理图为准",
        "notes": [
            "没有电容触摸，用数字触摸模块",
            "GPIO 更少，接线前先确认板子丝印",
        ],
    },
    "s3": {
        "chip": "s3",
        "name": "ESP32-S3",
        "led": 4,
        "buzzer": 5,
        "touch": 6,
        "has_touch": True,
        "adc": "1~10（ADC1）、11~20（ADC2，WiFi 开启时不可用）",
        "reserved": "26~32（SPI Flash / PSRAM）、19/20（USB）",
        "notes": [
            "有内置电容触摸（TouchPad），GPIO6 可直接接金属片",
            "GPIO45 / 46 是 strapping 脚，上电别拉错电平",
        ],
    },
    "s2": {
        "chip": "s2",
        "name": "ESP32-S2",
        "led": 4,
        "buzzer": 5,
        "touch": 6,
        "has_touch": True,
        "adc": "1~10（ADC1）、11~20（ADC2）",
        "reserved": "22~32（SPI Flash / PSRAM）",
        "notes": [
            "有内置电容触摸（TouchPad）",
            "没有蓝牙，只有 WiFi",
        ],
    },
}


def profile(chip=None):
    """返回当前（或指定）芯片的档案 dict。

    :param chip: 不传则自动识别；也可以传 "c3" / "ESP32C3" 这种字符串
    """
    key = chip_of(chip) if (chip is None or isinstance(chip, str)) else "esp32"
    cfg = dict(_PROFILES.get(key, _PROFILES["esp32"]))
    cfg["notes"] = list(cfg["notes"])          # 别让调用方改到表里
    cfg["detected"] = machine_name()
    return cfg


# 当前生效的档案，示例里直接 `cfg = board.CFG`
CFG = profile()


def summary():
    """一行摘要，启动时打印用。"""
    c = CFG
    return "%s（自动识别：%s）LED=GPIO%d BUZZER=GPIO%d TOUCH=GPIO%d 内置触摸=%s" % (
        c["name"],
        c["detected"] or "未知",
        c["led"],
        c["buzzer"],
        c["touch"],
        "有" if c["has_touch"] else "无",
    )
