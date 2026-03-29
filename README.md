# ☀ BulbControl

A macOS-native Menu Bar application and CLI tool to control Philips Hue Bluetooth-enabled bulbs directly via BLE (Bluetooth Low Energy), bypassing the Hue Bridge.

![Icon](https://img.shields.io/badge/macOS-Menu%20Bar-blue)
![Python](https://img.shields.io/badge/Python-3.9%2B-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

## Features

- **Menu Bar Access**: Quickly toggle power, adjust brightness, and apply presets from your macOS menu bar.
- **Status Monitoring**: Real-time feedback on current power state, brightness level, and active mode (Temperature/Color).
- **Rich Presets**: Includes official Hue ambiance scenes (Relax, Read, Concentrate, Energize) and fun dynamic effects.
- **Direct BLE Control**: No Bridge or account required—controls bulbs directly via GATT characteristics.
- **Standalone App**: Can be bundled as a native macOS `.app`.
- **CLI Tool**: Full-featured command-line interface for automation and terminal lovers.

## Installation

### Prerequisites

- macOS (with Bluetooth enabled)
- Python 3.9 or higher

### Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/YOUR_USERNAME/BulbControl.git
   cd BulbControl
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Menu Bar App
Run the application from source:
```bash
python3 bulb_control_app.py
```
Or build a standalone `.app` bundle:
```bash
python3 setup.py py2app
```
The application will appear in your `dist/` folder as `BulbControl.app`.

### CLI Tool
Use the command-line interface for quick actions:
```bash
# Scan for nearby bulbs
python3 bulb_control_cli.py scan

# Turn a bulb on by its MAC address
python3 bulb_control_cli.py on [ADDRESS]

# Set brightness (1-254)
python3 bulb_control_cli.py brightness [ADDRESS] 150
```

## Technical Details

This project uses the following characteristic UUIDs to communicate with Philips Hue BLE bulbs:
- **Power**: `932c32bd-0002-47a2-835a-a8d455b859dd`
- **Brightness**: `932c32bd-0003-47a2-835a-a8d455b859dd`
- **Color Temp**: `932c32bd-0004-47a2-835a-a8d455b859dd`
- **Color (XY)**: `932c32bd-0005-47a2-835a-a8d455b859dd`
- **Effects**: `932c32bd-0007-47a2-835a-a8d455b859dd`

## Stability & Performance

- **Thread-Safe UI**: Menu rebuilds and notifications are handled on the main macOS event loop to prevent system freezes.
- **Optimized BLE**: Consolidates commands and state refreshes into single connections to minimize radio usage and latency.
- **Concurrency Locking**: Prevents overlapping connection attempts to ensure hardware stability.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
