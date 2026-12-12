EVERYTHING HERE IS AI GENERATED, I MADE THIS BECAUSE THE ORIGINAL PROJECT CRASHES WHEN USING PROTON AND I WANTED TO TRY WARUDO FROM A LINUX SETUP.

Tested on a Fedora Setup

* Steam Link 
* Quest Pro
* Steam version of VRCFaceTracking with SteamLink VRCFT Module
* Warudo VMC Receiver (It needs to be above the SteamVR Character Tracker)

Feel free to suggest any changes, I make no promises of updating/fixing anything here tough.

# VRCFTtoVMCP-py

A shitty, vibe-coded Linux/Python "port" made in around 1 hour. Heavily based on https://github.com/tkns3/VRCFTtoVMCP/tree/master

It intercepts VRCFaceTracking's `/tracking/face/v1` OSC stream (default port `9000`), converts the 102-byte Unified Expressions blob into the 52 PerfectSync (ARKit) blendshapes + `/VMC/Ext/Set/Eye` gaze data, and blasts it out over VMCProtocol (default port `39539`). No WPF, no Windows, no GUI—just a headless Python script.

## Disclaimer
* Made in 30 minutes with pure vibes. Expect jank.
* Like the original, you can't run VRChat at the same time since this hogs port `9000`.
* Make sure the `config/` folder (`network.json` and `perfectsync_map.json`) stays in the same directory as `vrcft_to_vmcp.py`.

## Setup
1. Clone or download this folder and enter it:
```bash
cd VRCFTtoVMCP-py
```

2. Make the launcher script executable (it will automatically create `.venv` and install `requirements.txt` on first run):
```bash
chmod +x vrcft_to_vmcp.sh
```

*(Optional)* Manual setup if you don't want to use `run.sh`:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage
1. Start **VRCFaceTracking** (make sure it is outputting OSC to `127.0.0.1:9000`).
2. Start your VMCProtocol receiver (e.g., VirtualMotionCapture, Warudo, VSeeFace) listening on `127.0.0.1:39539`.
3. Run the bridge:

**Silent mode (status confirmations only):**
```bash
./vrcft_to_vmcp.sh
```

**Debug mode (prints live blendshape values every 1 second):**
```bash
./vrcft_to_vmcp.sh --print
```

## One-Click Desktop Shortcut (Linux)
To launch it from your app menu or desktop without opening a terminal manually, create `~/.local/share/applications/vrcft-to-vmcp.desktop` (update `/path/to/VRCFTtoVMCP-py` to your actual folder):

```ini
[Desktop Entry]
Type=Application
Name=VRCFT to VMCP
Comment=Bridge VRCFaceTracking OSC to VMCProtocol
Path=/path/to/VRCFTtoVMCP-py
Exec=/path/to/VRCFTtoVMCP-py/vrcft_to_vmcp.sh
Icon=input-gaming
Terminal=true
Categories=Utility;AudioVideo;
```

## Configuration
All settings live inside the `config/` directory:
* **`config/network.json`**: Change listening/target IP addresses, ports (`9000` / `39539`), and the outgoing VMC send rate (`send_rate`).
* **`config/perfectsync_map.json`**: Tweak blendshape weights, toggle `/VMC/Ext/Set/Eye` (`use_eye_target`), or adjust eye look multipliers.

## Credits
* Heavily based on: https://github.com/tkns3/VRCFTtoVMCP/tree/master