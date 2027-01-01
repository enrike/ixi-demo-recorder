"""Small real GTK file source for an X11 text/uri-list drag into Lauki.

Run using the system Python with python3-gi and gir1.2-gtk-3.0 installed.
No app controls or file-drop result are simulated.
"""
import sys
from pathlib import Path
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk

path = Path(sys.argv[1]).resolve()
window = Gtk.Window(title='Tutorial audio files')
window.set_default_size(260, 100)
window.set_resizable(False)
window.connect('destroy', Gtk.main_quit)
tile = Gtk.EventBox()
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
box.pack_start(Gtk.Image.new_from_icon_name('audio-x-generic', Gtk.IconSize.DIALOG), True, True, 2)
box.pack_start(Gtk.Label(label=path.name), False, False, 4)
tile.add(box)
tile.drag_source_set(Gdk.ModifierType.BUTTON1_MASK, [Gtk.TargetEntry.new('text/uri-list', 0, 0)], Gdk.DragAction.COPY)
tile.connect('drag-data-get', lambda widget, context, data, info, time: data.set_uris([path.as_uri()]))
window.add(tile)
window.show_all()
Gtk.main()
