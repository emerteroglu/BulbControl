import asyncio
import click
from bleak import BleakScanner, BleakClient

# Philips Hue BLE Service & Characteristic UUIDs
HUE_SERVICE_UUID = "932c32bd-0000-47a2-835a-a8d455b859dd"
HUE_ON_OFF_CHAR = "932c32bd-0002-47a2-835a-a8d455b859dd"
HUE_BRIGHTNESS_CHAR = "932c32bd-0003-47a2-835a-a8d455b859dd"
HUE_TEMP_CHAR = "932c32bd-0004-47a2-835a-a8d455b859dd"

async def _scan():
    """Scan for BulbControl (Hue BLE) devices."""
    print("Scanning for bulbs...")
    devices = await BleakScanner.discover(timeout=5.0)
    hue_devices = []
    for d in devices:
        if d.name and "Hue" in d.name:
            hue_devices.append(d)
    return hue_devices

async def _get_state(address: str, char_uuid: str):
    """Read a characteristic value from the bulb."""
    async with BleakClient(address) as client:
        return await client.read_gatt_char(char_uuid)

async def _set_power(address: str, on: bool):
    """Set power (on/off) for a specific bulb."""
    async with BleakClient(address) as client:
        value = bytearray([0x01 if on else 0x00])
        await client.write_gatt_char(HUE_ON_OFF_CHAR, value)
        print(f"Bulb {address} turned {'ON' if on else 'OFF'}")

async def _toggle_power(address: str):
    """Toggle the current power state."""
    async with BleakClient(address) as client:
        current_state = await client.read_gatt_char(HUE_ON_OFF_CHAR)
        is_on = current_state[0] == 0x01
        new_state = bytearray([0x00 if is_on else 0x01])
        await client.write_gatt_char(HUE_ON_OFF_CHAR, new_state)
        print(f"Bulb {address} toggled {'OFF' if is_on else 'ON'}")

async def _set_brightness(address: str, brightness: int):
    """Set brightness (0-254) for a specific bulb."""
    brightness = max(1, min(254, brightness))  # Clamp between 1-254 (0 usually turns it off)
    async with BleakClient(address) as client:
        value = bytearray([brightness])
        await client.write_gatt_char(HUE_BRIGHTNESS_CHAR, value)
        print(f"Bulb {address} brightness set to {brightness}")

async def _adjust_brightness(address: str, delta: int):
    """Adjust brightness relatively."""
    async with BleakClient(address) as client:
        current_val = await client.read_gatt_char(HUE_BRIGHTNESS_CHAR)
        new_val = max(1, min(254, current_val[0] + delta))
        await client.write_gatt_char(HUE_BRIGHTNESS_CHAR, bytearray([new_val]))
        print(f"Bulb {address} brightness adjusted to {new_val}")

async def _set_temp(address: str, mireds: int):
    """Set color temperature (153-500 mireds)."""
    mireds = max(153, min(500, mireds))
    async with BleakClient(address) as client:
        # 16-bit Little Endian
        value = mireds.to_bytes(2, byteorder='little')
        await client.write_gatt_char(HUE_TEMP_CHAR, value)
        print(f"Bulb {address} temperature set to {mireds} mireds")

@click.group()
def cli():
    """BulbControl: Hue BLE CLI Tool."""
    pass

@cli.command()
def scan():
    """Scan for nearby bulbs."""
    bulb_devices = asyncio.run(_scan())
    if not bulb_devices:
        print("No bulbs found.")
    else:
        for d in bulb_devices:
            print(f"Found: {d.name} [{d.address}]")

@cli.command()
@click.argument('address')
def on(address):
    """Turn a bulb ON."""
    asyncio.run(_set_power(address, True))

@cli.command()
@click.argument('address')
def off(address):
    """Turn a bulb OFF."""
    asyncio.run(_set_power(address, False))

@cli.command()
@click.argument('address')
def toggle(address):
    """Toggle a bulb's power."""
    asyncio.run(_toggle_power(address))

@cli.command()
@click.argument('address')
@click.argument('value', type=int)
def brightness(address, value):
    """Set brightness (1-254)."""
    asyncio.run(_set_brightness(address, value))

@cli.command()
@click.argument('address')
@click.argument('delta', type=int, default=25)
def brightness_up(address, delta):
    """Increase brightness."""
    asyncio.run(_adjust_brightness(address, delta))

@cli.command()
@click.argument('address')
@click.argument('delta', type=int, default=25)
def brightness_down(address, delta):
    """Decrease brightness."""
    asyncio.run(_adjust_brightness(address, -delta))

@cli.command()
@click.argument('address')
@click.argument('mireds', type=int)
def temp(address, mireds):
    """Set temperature (153=Cold, 500=Warm)."""
    asyncio.run(_set_temp(address, mireds))

@cli.command()
@click.argument('address')
def warm(address):
    """Set temperature to Warm (500 mireds)."""
    asyncio.run(_set_temp(address, 500))

@cli.command()
@click.argument('address')
def cold(address):
    """Set temperature to Cold (153 mireds)."""
    asyncio.run(_set_temp(address, 153))

if __name__ == "__main__":
    cli()
