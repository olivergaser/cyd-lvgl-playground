// LVGL test sketch for the ESP32-2432S028R "Cheap Yellow Display"
// Display: ILI9341 320x240 (SPI, TFT_eSPI)
// Touch:   XPT2046 (resistive) on its OWN separate SPI bus/pins - NOT shared
//          with the display on this board (CLK25/MOSI32/MISO39/CS33/IRQ36).
// Touch calibration data is stored in NVS (Preferences) so it survives reboots.

#include <lvgl.h>
#include <TFT_eSPI.h>
#include <Preferences.h>
#include <SPI.h>
#include <XPT2046_Touchscreen.h>

#define SCREEN_WIDTH  320
#define SCREEN_HEIGHT 240

#define XPT2046_CLK  25
#define XPT2046_MOSI 32
#define XPT2046_MISO 39
#define XPT2046_CS   33
#define XPT2046_IRQ  36

TFT_eSPI tft = TFT_eSPI();
Preferences prefs;

SPIClass touchscreenSPI(HSPI);
XPT2046_Touchscreen ts(XPT2046_CS, XPT2046_IRQ);

static lv_disp_draw_buf_t draw_buf;
static lv_color_t buf1[SCREEN_WIDTH * 40];

static lv_obj_t *counter_label;
static lv_obj_t *slider_label;
static int counter_count = 0;

// calData layout matches TFT_eSPI's own calibration format:
// [0]=x0 [1]=x-range [2]=y0 [3]=y-range [4]=flags(bit0 rotate,bit1 invert_x,bit2 invert_y)
static uint16_t calData[5];

void disp_flush(lv_disp_drv_t *disp, const lv_area_t *area, lv_color_t *color_p) {
  uint32_t w = (area->x2 - area->x1 + 1);
  uint32_t h = (area->y2 - area->y1 + 1);

  tft.startWrite();
  tft.setAddrWindow(area->x1, area->y1, w, h);
  tft.pushColors((uint16_t *)&color_p->full, w * h, true);
  tft.endWrite();

  lv_disp_flush_ready(disp);
}

// Debounced raw touch read: two samples must agree closely.
bool readRawTouch(uint16_t *x, uint16_t *y) {
  if (!ts.touched()) return false;
  TS_Point p1 = ts.getPoint();
  delay(1);
  if (!ts.touched()) return false;
  TS_Point p2 = ts.getPoint();
  if (abs((int)p1.x - (int)p2.x) > 80) return false;
  if (abs((int)p1.y - (int)p2.y) > 80) return false;
  *x = (uint16_t)p2.x;
  *y = (uint16_t)p2.y;
  return true;
}

void applyCalibration(uint16_t rawX, uint16_t rawY, uint16_t *outX, uint16_t *outY) {
  bool rotate  = calData[4] & 0x01;
  bool invertX = calData[4] & 0x02;
  bool invertY = calData[4] & 0x04;
  int32_t xx, yy;

  if (!rotate) {
    xx = (int32_t)(rawX - calData[0]) * SCREEN_WIDTH  / calData[1];
    yy = (int32_t)(rawY - calData[2]) * SCREEN_HEIGHT / calData[3];
  } else {
    xx = (int32_t)(rawY - calData[0]) * SCREEN_WIDTH  / calData[1];
    yy = (int32_t)(rawX - calData[2]) * SCREEN_HEIGHT / calData[3];
  }
  if (invertX) xx = SCREEN_WIDTH  - xx;
  if (invertY) yy = SCREEN_HEIGHT - yy;

  *outX = (uint16_t)xx;
  *outY = (uint16_t)yy;
}

void touchpad_read(lv_indev_drv_t *indev_driver, lv_indev_data_t *data) {
  uint16_t rawX, rawY, x, y;

  if (readRawTouch(&rawX, &rawY)) {
    applyCalibration(rawX, rawY, &x, &y);
    if (x < SCREEN_WIDTH && y < SCREEN_HEIGHT) {
      data->state = LV_INDEV_STATE_PR;
      data->point.x = x;
      data->point.y = y;
      return;
    }
  }
  data->state = LV_INDEV_STATE_REL;
}

void drawCrosshair(int cx, int cy, int size) {
  tft.drawLine(cx - size, cy, cx + size, cy, TFT_MAGENTA);
  tft.drawLine(cx, cy - size, cx, cy + size, TFT_MAGENTA);
}

// 4-point calibration: same min/max/swap/invert algorithm TFT_eSPI uses,
// applied to the raw XPT2046 readings from the dedicated touch SPI bus.
void calibrate_touch() {
  const int size = 15;
  int32_t values[8] = {0, 0, 0, 0, 0, 0, 0, 0};
  int cx[4] = { size, size, SCREEN_WIDTH - size - 1, SCREEN_WIDTH - size - 1 };
  int cy[4] = { size, SCREEN_HEIGHT - size - 1, size, SCREEN_HEIGHT - size - 1 };

  for (uint8_t i = 0; i < 4; i++) {
    tft.fillScreen(TFT_BLACK);
    drawCrosshair(cx[i], cy[i], size);
    tft.setTextColor(TFT_WHITE, TFT_BLACK);
    tft.setTextSize(2);
    tft.setCursor(40, SCREEN_HEIGHT / 2 - 10);
    tft.print("Kreuz beruehren");

    delay(500); // let the user release the previous point

    uint16_t x_tmp, y_tmp;
    for (uint8_t j = 0; j < 8; j++) {
      while (!readRawTouch(&x_tmp, &y_tmp)) delay(5);
      values[i * 2]     += x_tmp;
      values[i * 2 + 1] += y_tmp;
    }
    values[i * 2]     /= 8;
    values[i * 2 + 1] /= 8;
  }

  bool rotate = abs(values[0] - values[2]) > abs(values[1] - values[3]);
  int32_t x0, x1, y0, y1;

  if (!rotate) {
    x0 = (values[0] + values[2]) / 2;
    x1 = (values[4] + values[6]) / 2;
    y0 = (values[1] + values[5]) / 2;
    y1 = (values[3] + values[7]) / 2;
  } else {
    x0 = (values[1] + values[3]) / 2;
    x1 = (values[5] + values[7]) / 2;
    y0 = (values[0] + values[4]) / 2;
    y1 = (values[2] + values[6]) / 2;
  }

  bool invertX = false, invertY = false;
  if (x0 > x1) { int32_t t = x0; x0 = x1; x1 = t; invertX = true; }
  if (y0 > y1) { int32_t t = y0; y0 = y1; y1 = t; invertY = true; }

  x1 -= x0;
  y1 -= y0;
  if (x0 == 0) x0 = 1;
  if (x1 == 0) x1 = 1;
  if (y0 == 0) y0 = 1;
  if (y1 == 0) y1 = 1;

  calData[0] = x0;
  calData[1] = x1;
  calData[2] = y0;
  calData[3] = y1;
  calData[4] = (rotate ? 1 : 0) | (invertX ? 2 : 0) | (invertY ? 4 : 0);

  prefs.putBytes("calData", calData, sizeof(calData));

  tft.fillScreen(TFT_BLACK);
}

static void btn_event_cb(lv_event_t *e) {
  counter_count++;
  lv_label_set_text_fmt(counter_label, "Klicks: %d", counter_count);
}

static void slider_event_cb(lv_event_t *e) {
  lv_obj_t *slider = lv_event_get_target(e);
  lv_label_set_text_fmt(slider_label, "Wert: %d", (int)lv_slider_get_value(slider));
}

static void recal_event_cb(lv_event_t *e) {
  prefs.remove("calData");
  prefs.end();
  ESP.restart();
}

void build_ui() {
  lv_obj_t *scr = lv_scr_act();

  lv_obj_t *title = lv_label_create(scr);
  lv_label_set_text(title, "CYD LVGL Test - ESP32-2432S028R");
  lv_obj_align(title, LV_ALIGN_TOP_MID, 0, 10);

  lv_obj_t *btn = lv_btn_create(scr);
  lv_obj_set_size(btn, 140, 50);
  lv_obj_align(btn, LV_ALIGN_LEFT_MID, 20, -20);
  lv_obj_add_event_cb(btn, btn_event_cb, LV_EVENT_CLICKED, NULL);
  lv_obj_t *btn_label = lv_label_create(btn);
  lv_label_set_text(btn_label, "Tippen");
  lv_obj_center(btn_label);

  counter_label = lv_label_create(scr);
  lv_label_set_text(counter_label, "Klicks: 0");
  lv_obj_align_to(counter_label, btn, LV_ALIGN_OUT_BOTTOM_MID, 0, 10);

  lv_obj_t *slider = lv_slider_create(scr);
  lv_obj_set_width(slider, 140);
  lv_obj_align(slider, LV_ALIGN_RIGHT_MID, -20, -20);
  lv_obj_add_event_cb(slider, slider_event_cb, LV_EVENT_VALUE_CHANGED, NULL);

  slider_label = lv_label_create(scr);
  lv_label_set_text(slider_label, "Wert: 0");
  lv_obj_align_to(slider_label, slider, LV_ALIGN_OUT_BOTTOM_MID, 0, 10);

  lv_obj_t *recal_btn = lv_btn_create(scr);
  lv_obj_set_size(recal_btn, 200, 40);
  lv_obj_align(recal_btn, LV_ALIGN_BOTTOM_MID, 0, -10);
  lv_obj_add_event_cb(recal_btn, recal_event_cb, LV_EVENT_CLICKED, NULL);
  lv_obj_t *recal_label = lv_label_create(recal_btn);
  lv_label_set_text(recal_label, "Touch neu kalibrieren");
  lv_obj_center(recal_label);
}

void setup() {
  Serial.begin(115200);

  tft.init();
  tft.setRotation(1);

  touchscreenSPI.begin(XPT2046_CLK, XPT2046_MISO, XPT2046_MOSI, XPT2046_CS);
  ts.begin(touchscreenSPI);

  prefs.begin("touchcal", false);
  size_t len = prefs.getBytesLength("calData");
  if (len == sizeof(calData)) {
    prefs.getBytes("calData", calData, sizeof(calData));
    Serial.println("[touch] gespeicherte Kalibrierung geladen");
  } else {
    Serial.println("[touch] keine Kalibrierung gefunden, starte Kalibrierung");
    calibrate_touch();
  }

  lv_init();
  lv_disp_draw_buf_init(&draw_buf, buf1, NULL, SCREEN_WIDTH * 40);

  static lv_disp_drv_t disp_drv;
  lv_disp_drv_init(&disp_drv);
  disp_drv.hor_res = SCREEN_WIDTH;
  disp_drv.ver_res = SCREEN_HEIGHT;
  disp_drv.flush_cb = disp_flush;
  disp_drv.draw_buf = &draw_buf;
  lv_disp_drv_register(&disp_drv);

  static lv_indev_drv_t indev_drv;
  lv_indev_drv_init(&indev_drv);
  indev_drv.type = LV_INDEV_TYPE_POINTER;
  indev_drv.read_cb = touchpad_read;
  lv_indev_drv_register(&indev_drv);

  build_ui();

  Serial.println("[boot] LVGL Testprogramm bereit");
}

void loop() {
  static uint32_t last_tick = 0;
  uint32_t now = millis();
  lv_tick_inc(now - last_tick);
  last_tick = now;

  lv_timer_handler();
  delay(5);
}
