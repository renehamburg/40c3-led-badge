"""Einstieg fuer die gepackte App: startet die UI oder, als Unterprozess, das USB-Tool."""
import sys


def mac_app():
    """Server im Hintergrund, dazu ein normales Dock-Symbol: Klick oeffnet die UI, Beenden beendet alles."""
    import threading

    import AppKit
    import ui

    browser = "--no-browser" not in sys.argv

    def show():
        AppKit.NSWorkspace.sharedWorkspace().openURL_(AppKit.NSURL.URLWithString_(ui.URL))

    class BadgeDelegate(AppKit.NSObject):
        def applicationShouldHandleReopen_hasVisibleWindows_(self, app, visible):
            show()
            return True

        def applicationShouldTerminate_(self, app):
            return AppKit.NSTerminateCancel if ui.TRANSFER.locked() else AppKit.NSTerminateNow

    try:
        server = ui.make_server()
    except OSError:  # laeuft schon
        return browser and show()
    app = AppKit.NSApplication.sharedApplication()
    app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyRegular)
    delegate = BadgeDelegate.alloc().init()
    app.setDelegate_(delegate)
    bar, item, menu = AppKit.NSMenu.alloc().init(), AppKit.NSMenuItem.alloc().init(), AppKit.NSMenu.alloc().init()
    menu.addItemWithTitle_action_keyEquivalent_("40C3-Badge beenden", "terminate:", "q")
    item.setSubmenu_(menu)
    bar.addItem_(item)
    app.setMainMenu_(bar)
    server.quit = lambda: app.performSelectorOnMainThread_withObject_waitUntilDone_("terminate:", None, False)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    if browser:
        show()
    app.run()


def check():
    """Selbsttest nach dem Bauen: Ist alles eingepackt? Sucht und sendet nichts."""
    import bleak
    import ui
    if sys.platform == "darwin":
        import hid
        from bleak.backends.corebluetooth import client, scanner
        parts = (hid.device, client.BleakClientCoreBluetooth, scanner.BleakScannerCoreBluetooth)
    else:
        import usb.core
        parts = (usb.core.find,)
    assert all(parts) and bleak.BleakClient and len(ui.payload([{"text": "ok"}])) == 64 + 2 * 11
    print("Selbsttest ok")


if sys.argv[1:2] == ["--check"]:
    check()
elif sys.argv[1:2] == ["--badge-tool"]:
    import lednamebadge
    sys.argv = ["led-badge-11x44"] + sys.argv[2:]
    lednamebadge.main()
elif sys.platform == "darwin" and getattr(sys, "frozen", False):
    mac_app()
else:
    import ui
    ui.main()
