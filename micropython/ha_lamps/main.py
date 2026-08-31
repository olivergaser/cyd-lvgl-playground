import lvgl as lv
import lv_config
import machine

import secrets
import wifi
import ha_client
from lamps import LAMPS

print("[boot] connecting wifi...")
try:
    wifi.connect(secrets.WIFI_SSID, secrets.WIFI_PASSWORD)
    WIFI_OK = True
except Exception as e:
    print("[boot] wifi failed:", e)
    WIFI_OK = False

scr = lv.screen_active()
scr.set_style_bg_color(lv.color_hex(0x000000), lv.PART.MAIN | lv.STATE.DEFAULT)

title = lv.label(scr)
title.set_text("Home Assistant")
title.align(lv.ALIGN.TOP_MID, 0, 10)
title.set_style_text_color(lv.color_white(), lv.PART.MAIN | lv.STATE.DEFAULT)

status_label = lv.label(scr)
status_label.set_text("WLAN verbunden" if WIFI_OK else "WLAN Fehler")
status_label.align(lv.ALIGN.TOP_MID, 0, 30)
status_label.set_style_text_color(
    lv.color_hex(0x00FF00) if WIFI_OK else lv.color_hex(0xFF0000),
    lv.PART.MAIN | lv.STATE.DEFAULT,
)

# Container for the lamp buttons, wraps automatically if there are many lamps.
btn_container = lv.obj(scr)
btn_container.remove_style_all()
btn_container.set_size(220, 90)
btn_container.align(lv.ALIGN.TOP_MID, 0, 55)
btn_container.set_flex_flow(lv.FLEX_FLOW.ROW_WRAP)
btn_container.set_flex_align(
    lv.FLEX_ALIGN.SPACE_EVENLY, lv.FLEX_ALIGN.CENTER, lv.FLEX_ALIGN.CENTER
)

selected_label = lv.label(scr)
selected_label.set_text("")
selected_label.align(lv.ALIGN.CENTER, 0, 20)
selected_label.set_style_text_color(lv.color_white(), lv.PART.MAIN | lv.STATE.DEFAULT)

slider = lv.slider(scr)
slider.set_width(200)
slider.set_range(0, 100)
slider.align(lv.ALIGN.CENTER, 0, 60)

slider_label = lv.label(scr)
slider_label.set_text("Helligkeit: -")
slider_label.set_style_text_color(lv.color_white(), lv.PART.MAIN | lv.STATE.DEFAULT)
slider_label.align_to(slider, lv.ALIGN.OUT_BOTTOM_MID, 0, 10)

recal_btn = lv.button(scr)
recal_btn.set_size(200, 36)
recal_btn.align(lv.ALIGN.BOTTOM_MID, 0, -10)
recal_label = lv.label(recal_btn)
recal_label.set_text("Touch neu kalibrieren")
recal_label.center()


def on_recalibrate(e):
    lv_config.indev._cal.reset()
    machine.reset()


recal_btn.add_event_cb(on_recalibrate, lv.EVENT.CLICKED, None)

# --- lamp state -------------------------------------------------------

lamp_buttons = []  # (button, lamp dict) in LAMPS order
selected_index = 0


def brightness_to_pct(attributes):
    b = attributes.get("brightness")
    if b is None:
        return 0
    return round(b * 100 / 255)


def refresh_selected_ui():
    lamp = LAMPS[selected_index]
    selected_label.set_text(lamp["name"])
    btn, state = lamp_buttons[selected_index]
    pct = state.get("pct", 0)
    slider.set_value(pct, False)
    slider_label.set_text(f"Helligkeit: {pct}%")


def apply_button_style(btn, is_on):
    if is_on:
        btn.set_style_bg_color(lv.color_hex(0xFFC107), lv.PART.MAIN | lv.STATE.DEFAULT)
        btn.set_style_text_color(lv.color_hex(0x000000), lv.PART.MAIN | lv.STATE.DEFAULT)
    else:
        btn.set_style_bg_color(lv.color_hex(0x333333), lv.PART.MAIN | lv.STATE.DEFAULT)
        btn.set_style_text_color(lv.color_hex(0xFFFFFF), lv.PART.MAIN | lv.STATE.DEFAULT)


def make_lamp_click_handler(index):
    def handler(e):
        global selected_index
        selected_index = index
        lamp = LAMPS[index]
        btn, state = lamp_buttons[index]

        try:
            if state.get("on"):
                ha_client.turn_off(lamp["entity_id"])
                state["on"] = False
                state["pct"] = 0
            else:
                ha_client.turn_on(lamp["entity_id"])
                state["on"] = True
                if not state.get("pct"):
                    state["pct"] = 100
        except Exception as ex:
            print("[ha] toggle failed:", ex)

        apply_button_style(btn, state.get("on"))
        refresh_selected_ui()

    return handler


def on_slider_release(e):
    lamp = LAMPS[selected_index]
    btn, state = lamp_buttons[selected_index]
    pct = slider.get_value()
    slider_label.set_text(f"Helligkeit: {pct}%")

    try:
        if pct <= 0:
            ha_client.turn_off(lamp["entity_id"])
            state["on"] = False
            state["pct"] = 0
        else:
            ha_client.turn_on(lamp["entity_id"], brightness_pct=pct)
            state["on"] = True
            state["pct"] = pct
    except Exception as ex:
        print("[ha] brightness failed:", ex)

    apply_button_style(btn, state.get("on"))


def on_slider_drag(e):
    slider_label.set_text(f"Helligkeit: {slider.get_value()}%")


slider.add_event_cb(on_slider_drag, lv.EVENT.VALUE_CHANGED, None)
slider.add_event_cb(on_slider_release, lv.EVENT.RELEASED, None)

# --- build lamp buttons, fetch initial state from HA -------------------

for i, lamp in enumerate(LAMPS):
    state = {"on": False, "pct": 0}
    if WIFI_OK:
        try:
            data = ha_client.get_state(lamp["entity_id"])
            state["on"] = data.get("state") == "on"
            state["pct"] = brightness_to_pct(data.get("attributes", {}))
        except Exception as ex:
            print("[ha] get_state failed for", lamp["entity_id"], ":", ex)

    btn = lv.button(btn_container)
    btn.set_size(100, 50)
    apply_button_style(btn, state["on"])
    btn_label = lv.label(btn)
    btn_label.set_text(lamp["name"])
    btn_label.center()
    btn.add_event_cb(make_lamp_click_handler(i), lv.EVENT.CLICKED, None)

    lamp_buttons.append((btn, state))

if LAMPS:
    refresh_selected_ui()

print("[boot] HA Lampen-UI bereit")
