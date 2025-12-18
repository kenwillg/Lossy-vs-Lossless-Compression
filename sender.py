import socket
import numpy as np
import zlib
import struct
import time

HOST = '127.0.0.1'
PORT = 65432

def generate_sensor_data(n=1000):
    """Simulasi sensor: Sinus + Noise"""
    t = np.linspace(0, 10, n)
    data = 3.0 * np.sin(2 * np.pi * 0.5 * t) + np.random.normal(0, 0.2, n)
    return data.astype(np.float64)

def send_packet(sock, payload):
    """Kirim packet dengan header panjang (4 byte) di depannya"""
    # Header panjang payload (unsigned int)
    length_prefix = struct.pack('!I', len(payload))
    sock.sendall(length_prefix + payload)

def run_sender():
    # 1. Generate Data (Satu sumber untuk semua tes)
    raw_data = generate_sensor_data()
    print(f"Generated {len(raw_data)} samples of sensor data.")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        print(f"Connecting to {HOST}:{PORT}...")
        try:
            s.connect((HOST, PORT))
            
            # --- PENGIRIMAN 1: LOSSLESS (Zlib) ---
            print("Preparing Lossless Packet...")
            # Protocol: [ 'L' (1 byte) ] + [ Zlib Data ]
            compressed_data = zlib.compress(raw_data.tobytes())
            payload_lossless = b'L' + compressed_data
            
            send_packet(s, payload_lossless)
            print(f"✅ Sent Lossless Packet ({len(payload_lossless)} bytes)")
            
            time.sleep(0.5) # Jeda dikit biar napas
            
            # --- PENGIRIMAN 2: LOSSY (Quantization) ---
            print("Preparing Lossy Packet...")
            min_val = np.min(raw_data)
            max_val = np.max(raw_data)
            
            # Normalize & Quantize ke 8-bit (0-255)
            norm = (raw_data - min_val) / (max_val - min_val)
            quantized = (norm * 255).astype(np.uint8)
            
            # Protocol: [ 'Q' (1 byte) ] + [ Min (4b) ] + [ Max (4b) ] + [ Raw Uint8 ]
            header = struct.pack('!ff', min_val, max_val)
            payload_lossy = b'Q' + header + quantized.tobytes()
            
            send_packet(s, payload_lossy)
            print(f"✅ Sent Lossy Packet ({len(payload_lossy)} bytes)")
            
            print("\nAll data sent! Check receiver window.")
            
        except ConnectionRefusedError:
            print("❌ Gagal konek. Jalankan receiver.py dulu!")

if __name__ == "__main__":
    run_sender()