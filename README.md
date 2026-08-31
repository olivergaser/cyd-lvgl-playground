# CYD – Cheap Yellow Display

Dieses Repo enthält Firmware für zwei unterschiedliche "Cheap Yellow Display"
(CYD) Boards. Diese Datei beschreibt die Hardware selbst – nicht die
Programmlogik.

## Board 1 – ESP32-2432S028R (2,8", resistiv)

Das klassische CYD-Board: 2,8"-TFT, resistiver Touch, ESP32 auf gelber
Platine.

| Komponente | Chip / Typ |
|---|---|
| MCU | ESP32-D0WD-V3 (Dual-Core, 240 MHz, WiFi+BT), 4 MB Flash |
| Display | ILI9341-kompatibel, 2,8", 320×240 px, 16-bit RGB565 |
| Touch | XPT2046, resistiv (Stift/Fingernagel, kein Kapazitiv-Touch) |
| USB-UART-Brücke | CH340 (VID:PID `1a86:7523`) |
| Sonstiges | microSD-Slot, RGB-LED, ein Nutztaster |

> **Bekannter Defekt auf diesem konkreten Exemplar:** Das WLAN-Funkteil
> verbindet sich nicht zuverlässig (WLAN-Scan funktioniert einwandfrei,
> der eigentliche Verbindungsaufbau schlägt reproduzierbar über drei
> unabhängige Firmware-Stacks hinweg fehl - Arduino/ESP-IDF, offizielles
> MicroPython und lvgl_micropython). Andere Geräte verbinden sich problemlos
> mit demselben Netzwerk. Deutet auf einen Hardwaredefekt (Antenne/HF-Frontend)
> hin, nicht auf einen Software- oder Konfigurationsfehler.

### Display-Ansteuerung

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

### Touch-Ansteuerung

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

## Board 2 – ESP32-2432S024C (2,4", kapazitiv)

Kleinere CYD-Variante mit demselben ESP32-WROOM und derselben SPI-Verdrahtung
für das Display, aber komplett anderer Backlight- und Touch-Beschaltung.

| Komponente | Chip / Typ |
|---|---|
| MCU | ESP32-D0WD-V3, 4 MB Flash |
| Display | ILI9341-kompatibel, 2,4", 240×320 px nativ, 16-bit RGB565 |
| Touch | CST816-Familie (hier: Chip-ID `0xB7`, vermutlich CST816D/CST820), **kapazitiv über I2C** |

### Display-Ansteuerung

Identische SPI-Pins wie Board 1 (MOSI 13, MISO 12, SCLK 14, CS 15, DC 2),
**außer dem Backlight**:

| Signal | GPIO |
|---|---|
| Backlight | **27** (nicht 21 wie bei Board 1!) |

GPIO 21 ist auf diesem Board stattdessen der Touch-Interrupt-Pin - wer hier
versehentlich Board-1-Pinbelegung verwendet, sieht ein dauerhaft dunkles
Display, obwohl das Display selbst funktioniert.

### Touch-Ansteuerung

Kapazitiver Touch über I2C statt SPI:

| Signal | GPIO |
|---|---|
| SCL | 32 |
| SDA | 33 |
| RST | 25 |
| INT | 21 |

Der `cst816s`-Treiber aus lvgl_micropython ist in der vorkompilierten
Firmware nicht enthalten und muss als normale `.py`-Datei mit aufs Board
kopiert werden (siehe [`micropython/board2_24inch/`](micropython/board2_24inch/)).
Der Chip meldet Chip-ID `0xB7`, was vom Treiber standardmäßig nicht als
gültig erkannt wird (nur `0xB5`/`0xB6`) - die lokale Kopie des Treibers wurde
entsprechend erweitert. Ansonsten ist das Register-Protokoll identisch zum
CST816S.

## Firmware / Programme in diesem Repo

- [`cyd_lvgl_test/`](cyd_lvgl_test/) – Arduino/C++ für Board 1, TFT_eSPI +
  LVGL 8, eigene 4-Punkt-Touch-Kalibrierung, Kalibrierdaten in NVS
  (Preferences).
- [`micropython/`](micropython/) – MicroPython + LVGL 9
  ([lvgl_micropython](https://github.com/lvgl-micropython/lvgl_micropython)-
  Firmware).
  - `lv_config.py` / `main.py` – generisches LVGL-Testprogramm für Board 1.
  - [`board2_24inch/`](micropython/board2_24inch/) – `lv_config.py` +
    `cst816s.py` für Board 2 (2,4", kapazitiv).
  - [`ha_lamps/`](micropython/ha_lamps/) – Home-Assistant-Lampensteuerung:
    Buttons oben schalten Lampen an/aus, Slider unten stellt die Helligkeit
    der gerade ausgewählten Lampe ein. Zugangsdaten (WLAN, HA-URL, Token)
    liegen in einer lokalen, nicht eingecheckten `secrets.py`
    (`secrets_example.py` als Vorlage). Läuft mit dem `lv_config.py` von
    Board 2.
- [`wifi_test/`](wifi_test/) – Minimaler Arduino-Sketch, der sich nur mit dem
  WLAN verbindet und den Status über den Serial Monitor ausgibt. Wurde zur
  Diagnose des WLAN-Defekts auf Board 1 gebaut. Zugangsdaten in lokaler,
  nicht eingecheckter `wifi_secrets.h` (`wifi_secrets_example.h` als
  Vorlage).

Touch-Kalibrierung wird bei beiden Boards automatisch beim ersten Boot
durchlaufen und danach dauerhaft im NVS-Speicher des jeweiligen Boards
abgelegt (unabhängig, pro Gerät).
