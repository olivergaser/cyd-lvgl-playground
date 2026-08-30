# CYD – Cheap Yellow Display (ESP32-2432S028R)

Dieses Repo enthält zwei Firmware-Varianten (Arduino/LVGL und MicroPython/LVGL)
für dieselbe Hardware. Diese Datei beschreibt die Hardware selbst – nicht die
Programmlogik.

## Board

**ESP32-2432S028R**, bekannt als "Cheap Yellow Display" (CYD) – ein günstiges,
weit verbreitetes All-in-one-Board aus 2,8"-TFT, Touch und ESP32 auf einer
gelben Platine (daher der Name).

| Komponente | Chip / Typ |
|---|---|
| MCU | ESP32-D0WD-V3 (Dual-Core, 240 MHz, WiFi+BT), 4 MB Flash |
| Display | ILI9341-kompatibel, 2,8", 320×240 px, 16-bit RGB565 |
| Touch | XPT2046, resistiv (Stift/Fingernagel, kein Kapazitiv-Touch) |
| USB-UART-Brücke | CH340 (VID:PID `1a86:7523`) |
| Sonstiges | microSD-Slot, RGB-LED, ein Nutztaster |

Ermittelt u. a. über `esptool.py chip_id` / `flash_id` und den Boot-Log der
werksseitig installierten Firmware.

## Display-Ansteuerung

Das Display hängt per SPI am ESP32:

| Signal | GPIO |
|---|---|
| MOSI | 13 |
| MISO | 12 |
| SCLK | 14 |
| CS | 15 |
| DC | 2 |
| RST | nicht separat verdrahtet (-1) |
| Backlight | 21 |

Der Controller ist zwar als "ILI9341" beschriftet, verhält sich aber wie ein
**Klon mit abweichender Init-Sequenz**: Sowohl unter Arduino (TFT_eSPI:
`ILI9341_2_DRIVER` statt des Standardtreibers) als auch unter MicroPython
(lvgl_micropython: `display.init(2)` statt `display.init(1)`) braucht dieses
Board explizit die alternative Init-Variante – mit der Standard-Sequenz zeigt
das Display nur Bildrauschen.

Nativ adressiert der Controller das Panel als **240×320 (Hochformat)**. Das
physische Panel ist als Querformat in das Gehäuse eingebaut; die im
Arduino-Sketch genutzte Hardware-Rotation (MADCTL, `tft.setRotation(1)`)
funktioniert zuverlässig. Die getestete MicroPython-Firmware
(lvgl_micropython) drehte das Bild auf diesem Exemplar dagegen nicht sichtbar,
weshalb die MicroPython-Variante im nativen Hochformat läuft.

## Touch-Ansteuerung

Wichtig: **Display und Touch-Controller hängen an zwei komplett getrennten
SPI-Bussen**, nicht am selben Bus mit nur unterschiedlichem Chip-Select (ein
verbreiteter Irrtum bei generischen XPT2046-Treibern).

| Signal | GPIO |
|---|---|
| CLK | 25 |
| MOSI | 32 |
| MISO | 39 |
| CS | 33 |
| IRQ | 36 |

Der XPT2046 ist ein **resistiver** Touch-Controller: Er braucht spürbaren
Druck (Fingernagel oder ein nicht-metallischer Stift), ein leichter Fingertipp
wie bei kapazitiven Screens reicht oft nicht aus, um die interne
Druckschwelle zu überschreiten.

## Firmware-Varianten in diesem Repo

- [`cyd_lvgl_test/`](cyd_lvgl_test/) – Arduino/C++, TFT_eSPI + LVGL 8, eigene
  4-Punkt-Touch-Kalibrierung, Kalibrierdaten in NVS (Preferences).
- [`micropython/`](micropython/) – MicroPython + LVGL 9
  ([lvgl_micropython](https://github.com/lvgl-micropython/lvgl_micropython)-
  Firmware), Touch-Kalibrierung ebenfalls in NVS persistiert.

Beide Varianten sprechen dieselbe Hardware über dieselben Pins an, nur mit
unterschiedlichen Treiber-Stacks.
