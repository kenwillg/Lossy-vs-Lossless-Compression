import socket
import zlib
import struct
import numpy as np
import matplotlib.pyplot as plt

HOST = '127.0.0.1'
PORT = 65432

def recv_exact(sock, n):
    data = b''
    while len(data) < n:
        packet = sock.recv(n - len(data))
        if not packet: return None
        data += packet
    return data

def run_receiver():
    print(f"📡 Receiver listening on {HOST}:{PORT}...")
    results = {} 

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, PORT))
        s.listen()
        conn, addr = s.accept()
        
        with conn:
            print(f"✅ Connected by {addr}")
            
            # Loop menerima 2 paket
            for _ in range(2):
                len_bytes = recv_exact(conn, 4)
                if not len_bytes: break
                payload_len = struct.unpack('!I', len_bytes)[0]
                payload = recv_exact(conn, payload_len)
                
                msg_type = payload[0:1].decode('utf-8')
                data_body = payload[1:]
                
                if msg_type == 'L':
                    print("Processing Lossless Packet...")
                    decompressed = zlib.decompress(data_body)
                    signal = np.frombuffer(decompressed, dtype=np.float64)
                    results['Lossless'] = {'signal': signal, 'comp_size': len(payload)}
                    
                elif msg_type == 'Q':
                    print("Processing Lossy Packet...")
                    min_val = struct.unpack('!f', data_body[0:4])[0]
                    max_val = struct.unpack('!f', data_body[4:8])[0]
                    raw_uint8 = np.frombuffer(data_body[8:], dtype=np.uint8)
                    reconstructed = (raw_uint8 / 255.0) * (max_val - min_val) + min_val
                    results['Lossy'] = {'signal': reconstructed, 'comp_size': len(payload)}

    # --- BAGIAN PENTING: OUTPUT TABEL UNTUK LAPORAN ---
    if 'Lossless' in results and 'Lossy' in results:
        sig_l = results['Lossless']['signal']
        sig_q = results['Lossy']['signal']
        
        # 1. Hitung Ukuran Asli (Float64 = 8 bytes per sample)
        orig_size = len(sig_l) * 8 
        
        # 2. Ambil Compressed Size
        comp_size_l = results['Lossless']['comp_size']
        comp_size_q = results['Lossy']['comp_size']
        
        # 3. Hitung Rasio (Original / Compressed)
        ratio_l = orig_size / comp_size_l
        ratio_q = orig_size / comp_size_q
        
        # 4. Hitung Error (MSE)
        mse_l = 0.0 # Lossless pasti 0
        mse_q = np.mean((sig_l - sig_q) ** 2)

        print("\n" + "="*75)
        print(f"{'TUGAS 6: COMPRESSION ANALYSIS REPORT':^75}")
        print("="*75)
        
        # Header Tabel
        print(f"{'METRIC':<20} | {'LOSSLESS (ZLIB)':<20} | {'LOSSY (QUANTIZATION)':<20}")
        print("-" * 75)
        
        # Baris 1: Original Size
        print(f"{'Original Size':<20} | {orig_size:<15} B | {orig_size:<15} B")
        
        # Baris 2: Compressed Size
        print(f"{'Compressed Size':<20} | {comp_size_l:<15} B | {comp_size_q:<15} B")
        
        # Baris 3: Compression Ratio
        # Kita format tebal/jelas
        print(f"{'COMPRESSION RATIO':<20} | {ratio_l:<15.2f} x | {ratio_q:<15.2f} x")
        
        # Baris 4: Error (MSE)
        print(f"{'Mean Squared Error':<20} | {mse_l:<15.5f}   | {mse_q:<15.5f}  ")
        print("="*75)
        print("Note: Lossy uses 8-bit Quantization. Lossless uses Deflate algorithm.")

        # Plotting
        plt.figure(figsize=(10, 8))
        
        plt.subplot(2, 1, 1)
        plt.title(f"Lossless (Zlib) - Ratio: {ratio_l:.2f}x - Perfect Reconstruction")
        plt.plot(sig_l[:100], 'g-', label='Reconstructed')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        plt.subplot(2, 1, 2)
        plt.title(f"Lossy (Quantization) - Ratio: {ratio_q:.2f}x - MSE: {mse_q:.4f}")
        plt.plot(sig_l[:100], 'k-', alpha=0.3, label='Original')
        plt.step(range(100), sig_q[:100], 'r-', where='mid', label='Quantized')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show()

if __name__ == "__main__":
    run_receiver()