import lvgl as lv
import lv_config
import machine

counter = 0

scr = lv.screen_active()
scr.set_style_bg_color(lv.color_hex(0x000000), lv.PART.MAIN | lv.STATE.DEFAULT)

title = lv.label(scr)
title.set_text("CYD LVGL Test\n(MicroPython)")
title.set_style_text_align(lv.TEXT_ALIGN.CENTER, 0)
title.align(lv.ALIGN.TOP_MID, 0, 15)
title.set_style_text_color(lv.color_white(), lv.PART.MAIN | lv.STATE.DEFAULT)

btn = lv.button(scr)
btn.set_size(140, 50)
btn.align(lv.ALIGN.TOP_MID, 0, 80)

btn_label = lv.label(btn)
btn_label.set_text("Tippen")
btn_label.center()

counter_label = lv.label(scr)
counter_label.set_text("Klicks: 0")
counter_label.set_style_text_color(lv.color_white(), lv.PART.MAIN | lv.STATE.DEFAULT)
counter_label.align_to(btn, lv.ALIGN.OUT_BOTTOM_MID, 0, 10)


def on_btn_click(e):
    global counter
    counter += 1
    counter_label.set_text(f"Klicks: {counter}")


btn.add_event_cb(on_btn_click, lv.EVENT.CLICKED, None)

slider = lv.slider(scr)
slider.set_width(180)
slider.align(lv.ALIGN.CENTER, 0, 20)

slider_label = lv.label(scr)
slider_label.set_text("Wert: 0")
slider_label.set_style_text_color(lv.color_white(), lv.PART.MAIN | lv.STATE.DEFAULT)
slider_label.align_to(slider, lv.ALIGN.OUT_BOTTOM_MID, 0, 10)


def on_slider_change(e):
    slider_label.set_text(f"Wert: {slider.get_value()}")


slider.add_event_cb(on_slider_change, lv.EVENT.VALUE_CHANGED, None)

recal_btn = lv.button(scr)
recal_btn.set_size(200, 40)
recal_btn.align(lv.ALIGN.BOTTOM_MID, 0, -15)

recal_label = lv.label(recal_btn)
recal_label.set_text("Touch neu kalibrieren")
recal_label.center()


def on_recalibrate(e):
    lv_config.indev._cal.reset()
    machine.reset()


recal_btn.add_event_cb(on_recalibrate, lv.EVENT.CLICKED, None)

print("[boot] LVGL MicroPython Testprogramm bereit")
