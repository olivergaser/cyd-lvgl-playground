from micropython import const
import lvgl as lv
import machine
import lcd_bus
import i2c
import ili9341
import cst816s
import task_handler

# ============== Customize settings ============== #
# This is the 2.4" CYD variant (ESP32-2432S024C) - DIFFERENT hardware from
# the 2.8" resistive-touch board:
#   - backlight is on GPIO27, not GPIO21
#   - touch is a CST816-family CAPACITIVE controller on I2C, not XPT2046/SPI
_NATIVE_WIDTH = const(240)
_NATIVE_HEIGHT = const(320)
_DISPLAY_BGR = const(1)
_DISPLAY_RGB565_BYTE_SWAP = const(1)
_ALLOW_TOUCH_CAL = const(1)

# ============== Display / Indev initialization ============== #
_SPI_BUS_HOST = const(1)
_SPI_BUS_MOSI = const(13)
_SPI_BUS_MISO = const(12)
_SPI_BUS_SCK = const(14)
_DISPLAY_BUS_FREQ = const(24000000)
_DISPLAY_BUS_DC = const(2)
_DISPLAY_BUS_CS = const(15)
_DISPLAY_BACKLIGHT_PIN = const(27)

_TOUCH_I2C_HOST = const(0)
_TOUCH_I2C_SCL = const(32)
_TOUCH_I2C_SDA = const(33)
_TOUCH_RESET_PIN = const(25)

spi_bus = machine.SPI.Bus(
    host=_SPI_BUS_HOST,
    mosi=_SPI_BUS_MOSI,
    miso=_SPI_BUS_MISO,
    sck=_SPI_BUS_SCK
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
display.init(2)  # type2 init sequence, same ILI9341 clone as the 2.8" board
display.set_backlight(100)

DISPLAY_WIDTH = display.get_horizontal_resolution()
DISPLAY_HEIGHT = display.get_vertical_resolution()

touch_i2c_bus = i2c.I2C.Bus(
    host=_TOUCH_I2C_HOST,
    scl=_TOUCH_I2C_SCL,
    sda=_TOUCH_I2C_SDA,
    freq=400000,
    use_locks=False
)

touch_device = i2c.I2C.Device(
    bus=touch_i2c_bus,
    dev_id=cst816s.I2C_ADDR
)

indev = cst816s.CST816S(touch_device, reset_pin=_TOUCH_RESET_PIN)

if not indev.is_calibrated and _ALLOW_TOUCH_CAL:
    indev.calibrate()
    indev._cal.save()

task_handler.TaskHandler()
