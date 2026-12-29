"""Bluetooth-Upload (BLE). Gleiche Daten wie per USB, aber in Paketen von 16 Byte.

Protokoll: https://github.com/fossasia/badgemagic-firmware/blob/master/BadgeBLE.md
Ablauf und Pausen wie in der App von FOSSASIA (badgemagic-app, write_state.dart).
"""
import asyncio
import concurrent.futures
import threading

SERVICE = "0000fee0-0000-1000-8000-00805f9b34fb"
CHARACTERISTIC = "0000fee1-0000-1000-8000-00805f9b34fb"
NAMES = ("lsled", "vblab", "led badge magic")
PACKET = 16
PAUSE = 0.12  # Sekunden zwischen zwei Paketen
SCAN_SECONDS = 6

progress = {"done": 0, "total": 0}
_devices = {}  # Adresse -> BLEDevice der letzten Suche
_loop = None
_loop_lock = threading.Lock()


class BleError(Exception):
    """Meldung fuer die Oberflaeche."""


def packets(data):
    """Mit 1 bis 16 Nullbytes auffuellen (wie die FOSSASIA-App) und zerlegen."""
    data = data + bytes(PACKET - len(data) % PACKET)
    return [data[i:i + PACKET] for i in range(0, len(data), PACKET)]


def _explain(e):
    reason = getattr(getattr(e, "reason", None), "name", "")
    if isinstance(e, ImportError):
        return "Die Bluetooth-Bibliothek fehlt: .venv/bin/pip install bleak"
    if reason == "POWERED_OFF":
        return "Bluetooth ist am Rechner ausgeschaltet."
    if reason.startswith("DENIED"):
        return "Bluetooth ist nicht erlaubt. Mac: Systemeinstellungen > Datenschutz & Sicherheit > Bluetooth."
    return f"Bluetooth-Fehler: {e or type(e).__name__}"


def _run(coro, timeout):
    """bleak bindet gefundene Geraete an ihre Event-Loop, deshalb laeuft genau eine dauerhaft im Hintergrund."""
    global _loop
    with _loop_lock:
        if _loop is None:
            _loop = asyncio.new_event_loop()
            threading.Thread(target=_loop.run_forever, daemon=True).start()
    future = asyncio.run_coroutine_threadsafe(coro, _loop)
    try:
        return future.result(timeout)
    except concurrent.futures.TimeoutError:
        future.cancel()
        raise BleError("Bluetooth antwortet nicht. Ist der Zugriff erlaubt und Bluetooth an?") from None
    except BleError:
        raise
    except Exception as e:
        raise BleError(_explain(e)) from e


async def _scan():
    from bleak import BleakScanner
    found = await BleakScanner.discover(timeout=SCAN_SECONDS, return_adv=True)
    _devices.clear()
    result = []
    for device, adv in found.values():
        name = (adv.local_name or device.name or "").strip()
        known = name.lower() in NAMES
        if known or SERVICE in adv.service_uuids:  # FEE0 nutzen auch manche Fitnessarmbaender
            _devices[device.address] = device
            result.append({"address": device.address, "name": name or "ohne Namen", "known": known, "rssi": adv.rssi})
    return sorted(result, key=lambda d: (not d["known"], -d["rssi"]))


async def _send(address, data):
    from bleak import BleakClient
    device = _devices.get(address)
    if device is None:
        raise BleError("Bitte zuerst das Badge suchen und auswaehlen.")
    todo = packets(data)
    progress.update(done=0, total=len(todo))
    client = BleakClient(device, timeout=15)
    try:
        try:
            await client.connect()
        except Exception as e:
            raise BleError("Keine Verbindung. Zeigt das Badge noch das Bluetooth-Zeichen? Dann neu suchen.") from e
        if client.services.get_characteristic(CHARACTERISTIC) is None:
            raise BleError("Dieses Geraet ist kein passendes Badge.")
        await asyncio.sleep(0.3)
        for n, packet in enumerate(todo, 1):
            try:
                await asyncio.wait_for(client.write_gatt_char(CHARACTERISTIC, packet, response=True), 10)
            except Exception as e:
                # Manche Badges trennen sofort, wenn alles da ist.
                if n * PACKET >= len(data) and not client.is_connected:
                    break
                raise BleError(f"Verbindung bei Paket {n} von {len(todo)} abgerissen. Bitte noch einmal.") from e
            progress["done"] = n
            await asyncio.sleep(PAUSE)
        progress["done"] = len(todo)
    finally:
        try:
            await asyncio.wait_for(client.disconnect(), 3)
        except Exception:
            pass  # schon getrennt


def scan():
    """-> [{address, name, known, rssi}], staerkstes Signal zuerst."""
    return _run(_scan(), 90)  # beim ersten Mal wartet macOS auf die Freigabe durch den Benutzer


def send(address, data):
    _run(_send(address, data), 300)
