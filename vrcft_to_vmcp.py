import argparse
import json
from pathlib import Path
import threading
import time
from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_bundle_builder import IMMEDIATELY, OscBundleBuilder
from pythonosc.osc_message_builder import OscMessageBuilder
from pythonosc.osc_server import ThreadingOSCUDPServer
from pythonosc.udp_client import SimpleUDPClient

BASE_DIR = Path(__file__).parent
CONFIG_DIR = BASE_DIR / "config"
NETWORK_FILE = CONFIG_DIR / "network.json"
MAP_FILE = CONFIG_DIR / "perfectsync_map.json"

# CLI Flag for toggling 1-second console prints
parser = argparse.ArgumentParser(description="VRCFaceTracking to VMCProtocol Bridge")
parser.add_argument(
    "-p", "--print",
    action="store_true",
    help="Print live PerfectSync values every 1 second"
)
args = parser.parse_args()
ENABLE_PRINT = args.print

# 1. Load Network & Rate Configuration
with open(NETWORK_FILE, "r", encoding="utf-8") as f:
    net_cfg = json.load(f)

LISTEN_IP = net_cfg["listen_ip"]
LISTEN_PORT = net_cfg["listen_port"]
VMC_IP = net_cfg["vmc_ip"]
VMC_PORT = net_cfg["vmc_port"]
SEND_RATE = net_cfg["send_rate"]

# 2. Load PerfectSync Mapping Configuration
with open(MAP_FILE, "r", encoding="utf-8") as f:
    map_cfg = json.load(f)

UE_KEYS = map_cfg["ue_keys_order"]
PS_RULES = map_cfg["perfectsync_blendshapes"]
EYE_CFG = map_cfg["eye_target_config"]

# Live state dictionaries
ue_state = {key: 0.0 for key in UE_KEYS}
ps_state = {bs: 0.0 for bs in PS_RULES}
eye_target = {"x": 0.0, "y": 0.0, "z": 1.0}

lock = threading.Lock()
has_received = False
has_sent = False

def compute_perfectsync():
    for bs_name, rules in PS_RULES.items():
        val = sum(ue_state.get(src_key, 0.0) * weight for src_key, weight in rules)
        ps_state[bs_name] = min(max(val, 0.0), 1.0)

    if EYE_CFG["use_eye_target"]:
        left_x = ue_state["EyeLookInLeft"] - ue_state["EyeLookOutLeft"]
        right_x = ue_state["EyeLookOutRight"] - ue_state["EyeLookInRight"]
        avg_x = (left_x + right_x) * 0.5

        left_y = ue_state["EyeLookUpLeft"] - ue_state["EyeLookDownLeft"]
        right_y = ue_state["EyeLookUpRight"] - ue_state["EyeLookDownRight"]
        avg_y = (left_y + right_y) * 0.5

        mult_x = EYE_CFG["multiplier_right"] if avg_x >= 0 else EYE_CFG["multiplier_left"]
        mult_y = EYE_CFG["multiplier_up"] if avg_y >= 0 else EYE_CFG["multiplier_down"]

        eye_target["x"] = avg_x * mult_x
        eye_target["y"] = avg_y * mult_y
        eye_target["z"] = 1.0

def handle_face_v1(address, blob_data):
    global has_received
    if isinstance(blob_data, (bytes, bytearray)) and len(blob_data) == len(UE_KEYS):
        with lock:
            for i, key in enumerate(UE_KEYS):
                ue_state[key] = blob_data[i] / 255.0
            compute_perfectsync()
            if not has_received:
                has_received = True
                print(f"[OK] Receiving VRCFaceTracking data on {LISTEN_IP}:{LISTEN_PORT}")

def vmc_sender_loop():
    global has_sent
    client = SimpleUDPClient(VMC_IP, VMC_PORT)
    interval = 1.0 / SEND_RATE

    while True:
        with lock:
            ready = has_received
            ps_snapshot = dict(ps_state)
            eye_snapshot = dict(eye_target)

        if ready:
            bundle = OscBundleBuilder(IMMEDIATELY)

            # 1. Pack all 52 PerfectSync blendshapes
            for bs_name, val in ps_snapshot.items():
                msg = OscMessageBuilder(address="/VMC/Ext/Blend/Val")
                msg.add_arg(bs_name)
                msg.add_arg(float(val))
                bundle.add_content(msg.build())

            # 2. Pack Eye Target Position if enabled
            if EYE_CFG["use_eye_target"]:
                eye_msg = OscMessageBuilder(address="/VMC/Ext/Set/Eye")
                eye_msg.add_arg(1)
                eye_msg.add_arg(float(eye_snapshot["x"]))
                eye_msg.add_arg(float(eye_snapshot["y"]))
                eye_msg.add_arg(float(eye_snapshot["z"]))
                bundle.add_content(eye_msg.build())

            # 3. Apply blendshape frame
            apply_msg = OscMessageBuilder(address="/VMC/Ext/Blend/Apply")
            bundle.add_content(apply_msg.build())

            client.send(bundle.build())

            if not has_sent:
                has_sent = True
                print(f"[OK] Sending VMCProtocol stream to {VMC_IP}:{VMC_PORT} at {SEND_RATE} Hz\n")

        time.sleep(interval)

# Start OSC Listener & VMC Sender Threads
dispatcher = Dispatcher()
dispatcher.map("/tracking/face/v1", handle_face_v1)

server = ThreadingOSCUDPServer((LISTEN_IP, LISTEN_PORT), dispatcher)
threading.Thread(target=server.serve_forever, daemon=True).start()
threading.Thread(target=vmc_sender_loop, daemon=True).start()

print(f"Bridge started: Listening on {LISTEN_IP}:{LISTEN_PORT} -> Target {VMC_IP}:{VMC_PORT}")
if not ENABLE_PRINT:
    print("Live value printing is OFF (run with --print to view values every 1s).\n")

try:
    while True:
        time.sleep(1)
        if not ENABLE_PRINT:
            continue

        with lock:
            ready = has_received
            ps_snapshot = dict(ps_state)
            eye_snapshot = dict(eye_target)

        if not ready:
            print("Waiting for /tracking/face/v1 packets...")
            continue

        print("--- PerfectSync Snapshot ---")
        if EYE_CFG["use_eye_target"]:
            print(
                f"Eye Target: X={eye_snapshot['x']:+.3f}  "
                f"Y={eye_snapshot['y']:+.3f}  Z={eye_snapshot['z']:.1f}"
            )

        active = {k: v for k, v in ps_snapshot.items() if v > 0.0}
        if not active:
            print("All 52 PerfectSync blendshapes at 0.000")
        else:
            for bs, val in active.items():
                bar = "█" * int(val * 20)
                print(f"{bs:<22} {val:5.3f} | {bar}")
        print()

except KeyboardInterrupt:
    print("\nBridge stopped.")
