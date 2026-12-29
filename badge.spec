# Bauplan fuer PyInstaller, wird von build.sh benutzt.
import sys

MAC = sys.platform == "darwin"
a = Analysis(["badge_app.py"], pathex=["vendor/badge"], datas=[("vendor/badge/LICENSE", ".")],
             hiddenimports=["hid"] if MAC else ["usb.core", "usb.util", "usb.backend.libusb1"])
pyz = PYZ(a.pure)
if MAC:
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="40c3-badge", console=False)
    BUNDLE(COLLECT(exe, a.binaries, a.datas, name="40c3-badge"), name="40C3-Badge.app", bundle_identifier="badge.led.40c3",
           info_plist={"NSBluetoothAlwaysUsageDescription": "Damit werden deine Designs aufs LED-Badge uebertragen."})
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="40c3-badge", console=True)
