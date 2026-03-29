import rumps
import asyncio
import threading
import json
import os
from bleak import BleakClient, BleakScanner

# Configuration File
CONFIG_FILE = os.path.expanduser("~/.hue_ble_config.json")

# Philips Hue BLE UUIDs
HUE_ON_OFF_CHAR = "932c32bd-0002-47a2-835a-a8d455b859dd"
HUE_BRIGHTNESS_CHAR = "932c32bd-0003-47a2-835a-a8d455b859dd"
HUE_TEMP_CHAR = "932c32bd-0004-47a2-835a-a8d455b859dd"
HUE_COLOR_XY_CHAR = "932c32bd-0005-47a2-835a-a8d455b859dd"
HUE_EFFECT_CHAR = "932c32bd-0007-47a2-835a-a8d455b859dd"

# Official Hue Preset Data
PRESETS = {
    "Relax": {"temp": 444, "bright": 144},
    "Read": {"temp": 344, "bright": 254},
    "Concentrate": {"temp": 230, "bright": 254},
    "Energize": {"temp": 156, "bright": 254},
    "Arctic Aurora": {"xy": (0.2072, 0.4525), "bright": 180},
    "Savanna Sunset": {"xy": (0.5019, 0.4152), "bright": 180},
    "Tropical Twilight": {"xy": (0.33, 0.15), "bright": 180},
    "Party (Magenta)": {"xy": (0.41, 0.17), "bright": 254},
    "Neon Pink": {"xy": (0.38, 0.15), "bright": 254},
    "Neon Blue": {"xy": (0.15, 0.06), "bright": 254},
    "Gold": {"xy": (0.46, 0.44), "bright": 254},
    "🔥 Fireplace": {"effect": 0x02},
    "🕯️ Candle": {"effect": 0x01},
    "🌈 Prism": {"effect": 0x03},
    "✨ Sparkle": {"effect": 0x0a},
    "🛑 Stop Effect": {"effect": 0x00}
}

class BulbControlApp(rumps.App):
    def __init__(self):
        super(BulbControlApp, self).__init__("BulbControl", title="☀", quit_button="Quit")
        self.config = self._load_config()
        self.active_bulb = self.config.get("active_bulb")
        self.known_bulbs = self.config.get("known_bulbs", [])
        self.current_state = {"power": None, "brightness": None, "mode": None}
        self._conn_lock = threading.Lock()
        self.rebuild_menu()
        if self.active_bulb:
            self.refresh_state(None)

    def _load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    return json.load(f)
            except: pass
        return {"active_bulb": None, "known_bulbs": []}

    def _save_config(self):
        with open(CONFIG_FILE, 'w') as f:
            json.dump({"active_bulb": self.active_bulb, "known_bulbs": self.known_bulbs}, f)

    def _xy_to_bytes(self, x, y):
        x_int = int(x * 65535)
        y_int = int(y * 65535)
        return x_int.to_bytes(2, 'little') + y_int.to_bytes(2, 'little')

    def rebuild_menu(self):
        self.menu.clear()
        
        bulb_name = self.active_bulb["name"] if self.active_bulb else "No Bulb Selected"
        self.menu.add(rumps.MenuItem(f"Active: {bulb_name}"))
        
        if self.active_bulb and self.current_state["power"] is not None:
            power_str = "ON" if self.current_state["power"] else "OFF"
            bright_str = f"{self.current_state['brightness']}%" if self.current_state['brightness'] is not None else "?%"
            mode_str = self.current_state["mode"] or "Normal"
            self.menu.add(rumps.MenuItem(f"Status: {power_str} | {bright_str} | {mode_str}"))
        
        self.menu.add(rumps.MenuItem("Refresh Status", callback=self.refresh_state))
        self.menu.add(None)

        self.menu.add(rumps.MenuItem("Toggle Power", callback=self.toggle_power))
        
        brightness_menu = rumps.MenuItem("Brightness")
        brightness_menu.add(rumps.MenuItem("1% (Minimum)", callback=self.set_brightness_cmd))
        for p in [25, 50, 75, 100]:
            brightness_menu.add(rumps.MenuItem(f"{p}%", callback=self.set_brightness_cmd))
        self.menu.add(brightness_menu)

        self.menu.add(None)

        presets_menu = rumps.MenuItem("Presets")
        
        ambiance = rumps.MenuItem("Ambiance")
        for name in ["Relax", "Read", "Concentrate", "Energize"]:
            ambiance.add(rumps.MenuItem(name, callback=self.apply_preset_cmd))
        presets_menu.add(ambiance)

        nature = rumps.MenuItem("Nature Scenes")
        for name in ["Arctic Aurora", "Savanna Sunset", "Tropical Twilight"]:
            nature.add(rumps.MenuItem(name, callback=self.apply_preset_cmd))
        presets_menu.add(nature)

        fun = rumps.MenuItem("Fun & Iconic")
        for name in ["Party (Magenta)", "Neon Pink", "Neon Blue", "Gold"]:
            fun.add(rumps.MenuItem(name, callback=self.apply_preset_cmd))
        presets_menu.add(fun)

        effects = rumps.MenuItem("Dynamic Effects")
        for name in ["🔥 Fireplace", "🕯️ Candle", "🌈 Prism", "✨ Sparkle", "🛑 Stop Effect"]:
            effects.add(rumps.MenuItem(name, callback=self.apply_preset_cmd))
        presets_menu.add(effects)

        self.menu.add(presets_menu)
        self.menu.add(None)

        select_menu = rumps.MenuItem("Select Bulb")
        for b in self.known_bulbs:
            item = rumps.MenuItem(b["name"], callback=self.select_bulb)
            item.state = 1 if self.active_bulb and b["address"] == self.active_bulb["address"] else 0
            select_menu.add(item)
        
        if self.known_bulbs: select_menu.add(None)
        select_menu.add(rumps.MenuItem("Scan for Bulbs...", callback=self.scan_for_bulbs))
        self.menu.add(select_menu)
        self.menu.add(None)

    def _notify(self, title, subtitle, message):
        rumps.notification(title, subtitle, message)

    def _schedule_rebuild(self):
        # rumps.App is not fully thread-safe for menu modification.
        # We trigger a rebuild by setting a timer for 0 seconds, 
        # which rumps/PyObjC will handle on the main loop.
        def do_rebuild(_):
            self.rebuild_menu()
        timer = rumps.Timer(do_rebuild, 0.1)
        timer.stop() # Ensure it only runs once
        timer.start()

    def run_async(self, coro, success_msg=None, refresh_after=False):
        if not self.active_bulb and not "scan" in str(coro):
            self._notify("BulbControl Error", "No Bulb Selected", "Please select a bulb first.")
            return

        def wrapper():
            if not self._conn_lock.acquire(blocking=False):
                return # Avoid parallel connection attempts

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(coro)
                if refresh_after:
                    loop.run_until_complete(self._fetch_state_logic(internal=True))
                if success_msg: self._notify("BulbControl", "Success", success_msg)
            except Exception as e:
                self._notify("BulbControl Error", "Command Failed", str(e))
            finally:
                loop.close()
                self._conn_lock.release()
        
        threading.Thread(target=wrapper, daemon=True).start()

    # --- Callbacks ---

    def refresh_state(self, _):
        self.run_async(self._fetch_state_logic())

    async def _fetch_state_logic(self, internal=False):
        if not self.active_bulb: return
        
        async def logic():
            async with BleakClient(self.active_bulb["address"]) as client:
                await self._update_state_from_client(client)
            self._schedule_rebuild()

        if internal:
            # Called from within an existing loop in run_async
            async with BleakClient(self.active_bulb["address"]) as client:
                await self._update_state_from_client(client)
            self._schedule_rebuild()
        else:
            # Independent refresh
            await logic()

    async def _update_state_from_client(self, client):
        power = await client.read_gatt_char(HUE_ON_OFF_CHAR)
        bright = await client.read_gatt_char(HUE_BRIGHTNESS_CHAR)
        
        self.current_state["power"] = power[0] == 0x01
        self.current_state["brightness"] = int((bright[0] / 254) * 100)
        
        try:
            temp = await client.read_gatt_char(HUE_TEMP_CHAR)
            mireds = int.from_bytes(temp, 'little')
            self.current_state["mode"] = f"Temp ({mireds}K eq)" if 153 <= mireds <= 500 else "Color"
        except:
            self.current_state["mode"] = "Color/Effect"

    def select_bulb(self, sender):
        for b in self.known_bulbs:
            if b["name"] == sender.title:
                self.active_bulb = b
                break
        self._save_config()
        self.refresh_state(None)

    def scan_for_bulbs(self, _):
        self._notify("BulbControl", "Scanner", "Scanning for 5 seconds...")
        self.run_async(self._scan_logic())

    async def _scan_logic(self):
        devices = await BleakScanner.discover(timeout=5.0)
        found_any = False
        for d in devices:
            if d.name and "Hue" in d.name:
                if not any(b["address"] == d.address for b in self.known_bulbs):
                    self.known_bulbs.append({"name": d.name, "address": d.address})
                    found_any = True
        if found_any:
            self._save_config()
            self._schedule_rebuild()
            self._notify("BulbControl", "Scanner", "New bulbs found!")

    def toggle_power(self, _):
        async def logic():
            async with BleakClient(self.active_bulb["address"]) as client:
                state = await client.read_gatt_char(HUE_ON_OFF_CHAR)
                await client.write_gatt_char(HUE_ON_OFF_CHAR, bytearray([0x00 if state[0] == 0x01 else 0x01]))
        self.run_async(logic(), refresh_after=True)

    def set_brightness_cmd(self, sender):
        if "1%" in sender.title:
            val = 3
        else:
            percent = int(sender.title.replace("%", ""))
            val = int((percent / 100) * 254)
        
        async def logic():
            async with BleakClient(self.active_bulb["address"]) as client:
                await client.write_gatt_char(HUE_BRIGHTNESS_CHAR, bytearray([val]))
        self.run_async(logic(), refresh_after=True)

    def apply_preset_cmd(self, sender):
        preset = PRESETS.get(sender.title)
        if not preset: return
        
        async def logic():
            async with BleakClient(self.active_bulb["address"]) as client:
                if "temp" in preset or "xy" in preset:
                    await client.write_gatt_char(HUE_ON_OFF_CHAR, bytearray([0x01]))
                    if "bright" in preset:
                        await client.write_gatt_char(HUE_BRIGHTNESS_CHAR, bytearray([preset["bright"]]))
                    if "temp" in preset:
                        await client.write_gatt_char(HUE_TEMP_CHAR, preset["temp"].to_bytes(2, 'little'))
                    elif "xy" in preset:
                        await client.write_gatt_char(HUE_COLOR_XY_CHAR, self._xy_to_bytes(*preset["xy"]))
                elif "effect" in preset:
                    effect_id = preset["effect"]
                    payload = bytearray([0x01, 0x01, 0x01]) # Power On
                    payload += bytearray([0x02, 0x01, 0xFE]) # Max Brightness
                    payload += bytearray([0x06, 0x01, effect_id]) # Effect ID
                    if effect_id != 0x00:
                        payload += bytearray([0x08, 0x01, 0x64]) # Max Speed
                    
                    await client.write_gatt_char(HUE_EFFECT_CHAR, payload)
        
        self.run_async(logic(), success_msg=f"Applied {sender.title}", refresh_after=True)

if __name__ == "__main__":
    BulbControlApp().run()
