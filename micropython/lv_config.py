from micropython import const
import lvgl as lv
import machine
import lcd_bus
import ili9341
import xpt2046
import task_handler

# ============== Customize settings ============== #
# The ILI9341 panel is NATIVELY 240x320 (portrait GRAM layout).
# Landscape is achieved via LVGL's own software rotation (set_rotation),
# NOT by lying about the width/height here - that caused every row to
# overflow the real 240-column GRAM by 80px (the "1/4 noise" artifact).
_NATIVE_WIDTH = const(240)
_NATIVE_HEIGHT = const(320)
# Try DISPLAY_ROTATION._90 or ._270 below - whichever gives landscape
# with the USB port on the correct side.
_DISPLAY_ROTATION = lv.DISPLAY_ROTATION._90
# Set to True if red and blue are swapped on screen.
_DISPLAY_BGR = const(1)
# Set to 0 if colors still look wrong with both RGB and BGR.
_DISPLAY_RGB565_BYTE_SWAP = const(1)
# Allow interactive touch calibration on first boot (stored in NVS afterwards).
_ALLOW_TOUCH_CAL = const(1)

# ============== Display / Indev initialization ============== #
# Pin mapping is fixed on the CYD hardware (ESP32-2432S028R):
# display and touch controller are on two SEPARATE SPI buses.
_SPI_BUS_HOST = const(1)
_SPI_BUS_MOSI = const(13)
_SPI_BUS_MISO = const(12)
_SPI_BUS_SCK = const(14)
_INDEV_BUS_HOST = const(2)
_INDEV_BUS_MOSI = const(32)
_INDEV_BUS_MISO = const(39)
_INDEV_BUS_SCK = const(25)
_INDEV_DEVICE_FREQ = const(2000000)
_INDEV_DEVICE_CS = const(33)
_DISPLAY_BUS_FREQ = const(24000000)
_DISPLAY_BUS_DC = const(2)
_DISPLAY_BUS_CS = const(15)
_DISPLAY_BACKLIGHT_PIN = const(21)

spi_bus = machine.SPI.Bus(
    host=_SPI_BUS_HOST,
    mosi=_SPI_BUS_MOSI,
    miso=_SPI_BUS_MISO,
    sck=_SPI_BUS_SCK
)

indev_bus = machine.SPI.Bus(
    host=_INDEV_BUS_HOST,
    mosi=_INDEV_BUS_MOSI,
    miso=_INDEV_BUS_MISO,
    sck=_INDEV_BUS_SCK
)

indev_device = machine.SPI.Device(
    spi_bus=indev_bus,
    freq=_INDEV_DEVICE_FREQ,
    cs=_INDEV_DEVICE_CS
)

display_bus = lcd_bus.SPIBus(
    spi_bus=spi_bus,
    freq=_DISPLAY_BUS_FREQ,
    dc=_DISPLAY_BUS_DC,
    cs=_DISPLAY_BUS_CS
)

display = ili9341.ILI9341(
    data_bus=display_bus,
    display_width=_NATIVE_WIDTH,
    display_height=_NATIVE_HEIGHT,
    backlight_pin=_DISPLAY_BACKLIGHT_PIN,
    backlight_on_state=ili9341.STATE_PWM,
    color_space=lv.COLOR_FORMAT.RGB565,
    color_byte_order=ili9341.BYTE_ORDER_BGR if _DISPLAY_BGR else ili9341.BYTE_ORDER_RGB,
    rgb565_byte_swap=_DISPLAY_RGB565_BYTE_SWAP
)

display.set_power(True)
display.init(2)  # type2 init sequence - matches TFT_eSPI's ILI9341_2_DRIVER variant
display.set_backlight(100)
# NOTE: display.set_rotation() to landscape did not actually rotate the
# rendered output on this unit (still portrait-shaped after calling it).
# Running in native portrait (240x320) instead, since that's proven to work.

DISPLAY_WIDTH = display.get_horizontal_resolution()
DISPLAY_HEIGHT = display.get_vertical_resolution()

indev = xpt2046.XPT2046(device=indev_device)

# Calibration data persists in NVS - only runs again after indev._cal.reset().
if not indev.is_calibrated and _ALLOW_TOUCH_CAL:
    indev.calibrate()
    indev._cal.save()

task_handler.TaskHandler()
