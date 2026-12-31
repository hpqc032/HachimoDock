#!/usr/bin/env python3
"""Exercises caret position with a local, synthetic textarea in WebKitGTK 4.1."""
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")
from gi.repository import GLib, Gtk, WebKit2

html = """<!DOCTYPE html>
<meta charset="utf-8">
<style>
  html,body {margin:0;overflow:hidden;font:16px sans-serif}
  #scroller {height:330px;overflow:auto;margin:16px}
  #spacer {height:160px}
  textarea {display:block;margin:12px 42px;width:300px;height:72px;font:16px sans-serif}
  #bottom {height:700px}
</style>
<section id="scroller"><div id="spacer"></div>
<textarea aria-label="Synthetic input">test</textarea><div id="bottom"></div></section>
<script>
  const box = document.querySelector('textarea');
  const scroller = document.querySelector('#scroller');
  const spacer = document.querySelector('#spacer');
  function step(label, offset, space) {
    box.blur();
    spacer.style.height = space + 'px';
    scroller.scrollTop = offset;
    box.focus({preventScroll:true});
    box.setSelectionRange(4, 4);
    document.execCommand("insertText", false, label);
    requestAnimationFrame(() => {
      const rect = box.getBoundingClientRect();
      window.webkit.messageHandlers.geometry.postMessage(
        label + ' scroll=' + scroller.scrollTop +
        ' textarea=(x:' + rect.left + ' y:' + rect.top + ' h:' + rect.height + ')');
    });
  }
  setTimeout(() => step('A', 0, 160), 650);
  setTimeout(() => step('B', 350, 510), 1600);
  setTimeout(() => step('C', 170, 390), 2550);
</script>
"""

manager = WebKit2.UserContentManager()
manager.register_script_message_handler("geometry")
class Recorder(WebKit2.InputMethodContext):
    composing = ""
    def do_get_preedit(self):
        return self.composing, [], len(self.composing)
    def do_reset(self):
        self.composing = ""
    def compose(self, label):
        self.composing = "ni hao"
        print("PREEDIT " + label, flush=True)
        self.emit("preedit-started")
        self.emit("preedit-changed")
        GLib.timeout_add(220, self.finish)
        return GLib.SOURCE_REMOVE
    def finish(self):
        self.composing = ""
        self.emit("preedit-finished")
        return GLib.SOURCE_REMOVE
    def do_notify_cursor_area(self, x, y, width, height):
        print(f"RECORDER x={x} y={y} w={width} h={height}", flush=True)
    def do_notify_focus_in(self):
        print("RECORDER focus in", flush=True)
    def do_notify_focus_out(self):
        print("RECORDER focus out", flush=True)

def geometry(_, result):
    fixture = result.get_js_value().to_string()
    print("FIXTURE " + fixture, flush=True)
    if recorder is not None:
        GLib.timeout_add(150, recorder.compose, fixture.split()[0])
manager.connect("script-message-received::geometry", geometry)
window = Gtk.Window(title="Temporary WebKitGTK caret reproduction")
window.set_default_size(540, 430)
web = WebKit2.WebView.new_with_user_content_manager(manager)
import os
recorder = Recorder() if os.getenv("RECORD_CONTEXT") else None
if recorder is not None:
    web.set_input_method_context(recorder)
window.add(web)
window.connect("destroy", Gtk.main_quit)
window.show_all()
web.grab_focus()
web.load_html(html, "about:blank")
def close():
    window.destroy()
    return GLib.SOURCE_REMOVE
GLib.timeout_add(4200, close)
Gtk.main()
