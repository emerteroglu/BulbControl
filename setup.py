from setuptools import setup

APP = ['bulb_control_app.py']
DATA_FILES = []
OPTIONS = {
    'argv_emulation': False, # Disabled to fix Carbon framework error on modern macOS
    'plist': {
        'LSUIElement': True, # Hide from Dock, stay in Menu Bar
        'NSBluetoothAlwaysUsageDescription': 'This app needs Bluetooth to control your Philips Hue bulbs.',
    },
    'packages': ['rumps', 'bleak', 'asyncio', 'objc', 'Foundation', 'AppKit'],
}

setup(
    app=APP,
    name="BulbControl",
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)
