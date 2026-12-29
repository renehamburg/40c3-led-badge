"""Tests ohne echtes Badge: .venv/bin/python -m unittest test_badge"""
import asyncio
import json
import socket
import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path
from unittest import mock

import badge_ble
import editor
import ui
import lednamebadge

FRAME = ["1" + "0" * 43] + ["0" * 44] * 10
MIX = [{"id": "rocket", "speed": 5, "blink": True}, {"text": "Hallo 23:42", "speed": 6, "mode": 0, "ants": True},
       {"id": "sudo", "speed": 3, "mode": 7, "blink": True, "ants": True}]


def usb_bytes(slots):
    """Was das USB-Tool mit dem echten Aufruf aus upload() schreiben wuerde."""
    sent = []

    def tool(cmd, **kwargs):
        with mock.patch.object(sys, "argv", cmd[1:]), \
                mock.patch.object(lednamebadge.LedNameBadge, "write", lambda buf, *a: sent.append(bytes(buf))):
            lednamebadge.main()
        return types.SimpleNamespace(returncode=0)
    with mock.patch.object(ui.subprocess, "run", tool):
        ui.upload(slots)
    return sent[0]


def without_date(data):
    return data[:38] + data[44:]


def request(path, body=None, **headers):
    a, b = socket.socketpair()
    a.settimeout(10)
    raw = b"" if body is None else json.dumps(body).encode()
    head = {"Host": f"127.0.0.1:{ui.PORT}", "Content-Type": "application/json", "Content-Length": len(raw), **headers}
    lines = [f"{'GET' if body is None else 'POST'} {path} HTTP/1.0"] + [f"{k.replace('_', '-')}: {v}" for k, v in head.items()]
    server = types.SimpleNamespace(quit=lambda: None)

    def serve():
        ui.Handler(b, ("127.0.0.1", 1), server)
        b.close()
    threading.Thread(target=serve, daemon=True).start()
    a.sendall("\r\n".join(lines).encode() + b"\r\n\r\n" + raw)
    out = b"".join(iter(lambda: a.recv(65536), b""))
    a.close()
    head, _, content = out.partition(b"\r\n\r\n")
    return int(head.split()[1]), content


class Data(unittest.TestCase):
    def test_bluetooth_sends_the_same_bytes_as_usb(self):
        for slots in (MIX, MIX[:1], [{"text": "a"}], [{"id": "hex", "mode": 8, "speed": 8}] * 8):
            self.assertEqual(without_date(ui.payload(slots)), without_date(usb_bytes(slots)))

    def test_border_and_blink_reach_the_right_slots(self):
        head = ui.payload(MIX)
        self.assertEqual((head[6], head[7]), (0b101, 0b110))  # Bit = Slot, unbelegte Slots bleiben 0
        self.assertEqual(ui.payload([{"text": "a"}])[6:8], bytes(2))

    def test_text_is_never_a_file_name(self):
        for text in ("nick.png", "gfx/hex.png", ":HEART:", "--help"):
            buf, cols = ui.SimpleTextAndIcons(48).bitmap_text(ui.clean_text(text)[1])
            self.assertEqual(ui.payload([{"text": text}])[64:], bytes(buf), text)
            self.assertEqual(cols, ui.cost({"text": text}))

    def test_bad_slots_give_a_message(self):
        for slots in ([], [{"text": "a"}] * 9, [{"id": "rocket"}] * 5, [{"text": "\u4e2d"}], [{"id": "gibtsnicht"}], {}):
            ok, message = ui.upload(slots, preview=True)
            self.assertFalse(ok)
            self.assertTrue(message)

    def test_folder_with_12_keeps_the_badge_type(self):
        with mock.patch.object(ui.subprocess, "run", return_value=types.SimpleNamespace(returncode=0)) as run:
            self.assertTrue(ui.upload(MIX)[0])
        self.assertEqual(run.call_args.args[0][1], "led-badge-11x44.py")

    def test_only_one_transfer_at_a_time(self):
        with ui.TRANSFER:
            self.assertFalse(ui.upload(MIX, preview=True)[0])
            self.assertFalse(ui.upload_ble("x", MIX)[0])
        self.assertTrue(ui.upload(MIX, preview=True)[0])


class Store(unittest.TestCase):
    def load(self, content):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "mydesigns.json"
            store.write_text(content)
            with mock.patch.object(editor, "STORE", store):
                editor.load()
            found, kept = dict(editor.MINE), (Path(tmp) / "mydesigns.defekt.json").exists()
        for key in found:
            editor._unregister(key)
        return found, kept

    def test_good_file(self):
        found, kept = self.load(json.dumps({"my_1": {"name": "ok", "speed": 99, "frames": [FRAME]}}))
        self.assertEqual((found["my_1"]["speed"], kept), (8, False))

    def test_bad_files_are_set_aside(self):
        rocket = ui.CATALOG["rocket"]
        for bad in ("kein json", "[]", '{"my_1": []}', '{"my_1": {"name": "x", "frames": []}}',
                    json.dumps({"my_1": {"name": "x", "frames": [["1" * 60] * 20]}}),
                    json.dumps({"rocket": {"name": "x", "speed": 4, "frames": [FRAME]}})):
            self.assertEqual(self.load(bad), ({}, True), bad)
        self.assertIs(ui.CATALOG["rocket"], rocket)


class FakeClient:
    fail_at, drop_at, has_char, sent = None, None, True, []

    def __init__(self, device, timeout):
        self.is_connected = False
        self.services = types.SimpleNamespace(get_characteristic=lambda uuid: object() if self.has_char else None)

    async def connect(self):
        self.is_connected = True

    async def disconnect(self):
        self.is_connected = False

    async def write_gatt_char(self, char, packet, response):
        FakeClient.sent.append(packet)
        if len(FakeClient.sent) == self.fail_at:
            self.is_connected = False
            raise RuntimeError("disconnected")


class FakeScanner:
    @staticmethod
    async def discover(timeout, return_adv):
        def entry(address, name, uuids, rssi):
            return types.SimpleNamespace(address=address, name=name), types.SimpleNamespace(local_name=name, service_uuids=uuids, rssi=rssi)
        rows = (("A", "LSLED", [badge_ble.SERVICE], -80), ("B", "LSLED", [], -40), ("C", "Armband", [badge_ble.SERVICE], -30),
                ("D", "Kopfhoerer", [], -20), ("E", None, [], -10))
        return {r[0]: entry(*r) for r in rows}


class Bluetooth(unittest.TestCase):
    def setUp(self):
        FakeClient.sent, FakeClient.fail_at, FakeClient.has_char = [], None, True
        fake = types.SimpleNamespace(BleakClient=FakeClient, BleakScanner=FakeScanner)
        for p in (mock.patch.dict(sys.modules, bleak=fake), mock.patch.object(badge_ble, "PAUSE", 0)):
            p.start()
            self.addCleanup(p.stop)
        badge_ble._devices.clear()

    def test_scan_lists_badges_strongest_first(self):
        self.assertEqual([(d["address"], d["known"]) for d in badge_ble.scan()], [("B", True), ("A", True), ("C", False)])

    def test_packets(self):
        for size in (1, 15, 16, 17, 64, 8182):
            parts = badge_ble.packets(b"x" * size)
            self.assertEqual({len(p) for p in parts}, {16})
            self.assertEqual(b"".join(parts).rstrip(b"\0"), b"x" * size)
            self.assertEqual(len(parts), size // 16 + 1)

    def test_everything_arrives_in_order(self):
        badge_ble.scan()
        ok, message = ui.upload_ble("A", MIX)
        self.assertTrue(ok, message)
        self.assertEqual(without_date(b"".join(FakeClient.sent)).rstrip(b"\0"), without_date(ui.payload(MIX)).rstrip(b"\0"))
        self.assertEqual(badge_ble.progress["done"], badge_ble.progress["total"])

    def test_disconnect_counts_as_success_only_at_the_end(self):
        badge_ble.scan()
        data = b"x" * 64  # 4 Pakete Inhalt, 1 Paket Nullen
        for fail_at, good in ((5, True), (4, True), (3, False), (1, False)):
            FakeClient.sent, FakeClient.fail_at = [], fail_at
            if good:
                badge_ble.send("A", data)
            else:
                self.assertRaises(badge_ble.BleError, badge_ble.send, "A", data)

    def test_wrong_or_unknown_device(self):
        self.assertFalse(ui.upload_ble("A", MIX)[0])  # noch nicht gesucht
        badge_ble.scan()
        FakeClient.has_char = False
        self.assertFalse(ui.upload_ble("C", MIX)[0])
        self.assertEqual(FakeClient.sent, [])

    def test_errors_are_explained(self):
        reason = types.SimpleNamespace(name="POWERED_OFF")
        error = type("E", (Exception,), {"reason": reason})()
        with mock.patch.object(FakeScanner, "discover", side_effect=error):
            self.assertRaisesRegex(badge_ble.BleError, "ausgeschaltet", badge_ble.scan)

    def test_real_library_has_what_we_use(self):
        mock.patch.stopall()
        try:
            from bleak import BleakClient, BleakScanner
        except ImportError:
            self.skipTest("bleak nicht installiert")
        self.assertTrue(asyncio.iscoroutinefunction(BleakClient.write_gatt_char) and BleakScanner.discover)


class Web(unittest.TestCase):
    def test_foreign_pages_are_locked_out(self):
        for path in ("/upload", "/api/save", "/api/delete", "/api/ble/scan", "/api/ble/upload", "/api/quit"):
            for bad in ({"Origin": "https://evil.example"}, {"Origin": "null"}, {"Host": "evil.example"}, {"Content_Type": "text/plain"}):
                headers = {k.replace("_", "-"): v for k, v in bad.items()}
                self.assertEqual(request(path, {}, **headers)[0], 403, (path, bad))
        self.assertEqual(request("/", Host="evil.example")[0], 403)

    def test_pages_and_errors(self):
        for path in ("/", "/editor", "/api/designs", "/gif/rocket", "/textgif?text=a", "/api/ble/status"):
            self.assertEqual(request(path)[0], 200, path)
        self.assertEqual(request("/ui.py")[0], 404)
        self.assertFalse(json.loads(request("/api/ble/upload", {})[1])["ok"])
        with ui.TRANSFER:
            self.assertFalse(json.loads(request("/api/quit", {})[1])["ok"])


if __name__ == "__main__":
    unittest.main()
