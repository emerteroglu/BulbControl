# BulbControl: Philips Hue BLE Terminal/Menu Bar Controller

## Project Overview
A macOS-native tool to control Philips Hue Bluetooth-enabled bulbs directly via GATT characteristics, bypassing the Hue Bridge.

## Technical Mandates
- **Language**: Python 3.9+
- **Core Libraries**: 
  - `bleak` for asynchronous Bluetooth Low Energy communication.
  - `rumps` for the macOS Menu Bar interface.
  - `py2app` for bundling into a standalone `.app`.
- **Target Characteristic UUIDs**:
  - Power: `932c32bd-0002-47a2-835a-a8d455b859dd`
  - Brightness: `932c32bd-0003-47a2-835a-a8d455b859dd`
  - Color Temp: `932c32bd-0004-47a2-835a-a8d455b859dd`
  - Color (XY): `932c32bd-0005-47a2-835a-a8d455b859dd`
  - Effects (TLV): `932c32bd-0007-47a2-835a-a8d455b859dd`

## Known Bulbs & Config
- **Active Address**: Managed in `~/.hue_ble_config.json`.
- **Primary Tested Bulb**: `76799E6B-903E-C7FF-EEB7-811455129EF7`

## Build Instructions
- To run from source: `python3 bulb_control_app.py`
- To build standalone app: `rm -rf build dist && python3 setup.py py2app`

## Current Status (2026-03-19)
- **Menu Bar App**: Fully functional with toggle, brightness (including 1% minimum), color temp, XY color presets, and dynamic effects (Candle, Fireplace, etc.).
- **Dynamic Effects**: Enhanced with maximum speed and brightness in the TLV payload for high visibility.
- **Standalone App**: Bundled as `dist/HueMenuBarApp.app` using `py2app` (fixing the Carbon framework error by disabling `argv_emulation`).
- **Persistence**: Bulb selection and discovery are saved to `~/.hue_ble_config.json`.
