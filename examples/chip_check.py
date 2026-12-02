# -*- coding: utf-8 -*-
"""芯片自检：拷到板子上跑一次，就知道自己是哪块芯片、该用哪些脚。

用法（任选一种）：
1. 拷 board_pins.py + 本文件到板子，REPL 里执行：
       import chip_check
2. 或者把本文件内容整个粘进 REPL

输出示例（ESP32-C3）：
    ESP32-C3（自动识别：ESP32C3 module with ESP32C3）LED=GPIO4 BUZZER=GPIO5 TOUCH=GPIO6 内置触摸=无
      · 没有内置电容触摸：GPIO6 要接 TTP223 之类的数字触摸模块，代码自动走数字轮询
      ...
"""

import board_pins as board

try:
    import machine  # noqa: F401       仅用来判断是不是真板子
    _ON_DEVICE = True
except ImportError:
    _ON_DEVICE = False

cfg = board.CFG

print("=" * 56)
print(" 芯片自检")
print("=" * 56)
if not _ON_DEVICE:
    print("⚠ 当前不是 MicroPython 板子（在电脑上跑），下面按 ESP32 兜底显示")
    print("  真实的芯片信息请把本文件和 board_pins.py 拷到板子上再跑")
    print("-" * 56)
print("型号字符串 :", cfg["detected"] or "读不到")
print("归一代号   :", cfg["chip"])
print("建议引脚   : LED=GPIO%d  BUZZER=GPIO%d  TOUCH=GPIO%d"
      % (cfg["led"], cfg["buzzer"], cfg["touch"]))
print("内置触摸   :", "有（TouchPad）" if cfg["has_touch"] else "无（要外接数字触摸模块）")
print("ADC 可用   :", cfg["adc"])
print("预留/勿用  :", cfg["reserved"])
print("-" * 56)
for n in cfg["notes"]:
    print(" ·", n)
print("=" * 56)

# 顺便看看内存，C3 只有 400KB SRAM
try:
    import gc
    gc.collect()
    print("可用内存   : %.1f KB" % (gc.mem_free() / 1024))
except Exception:
    pass
