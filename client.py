import socket, ssl, json, os, sys, time
from protocol import (send_message, recv_message,
                      MSG_UPLOAD_REQUEST, MSG_DOWNLOAD_RESPONSE, MSG_ERROR)

MASTER_HOST = 'localhost'
MASTER_PORT = 9000

def upload_and_convert(filepath: str, target_format: str):
    if not os.path.exists(filepath):
        print(f"[ERROR] File not found: {filepath}")
        return None, None

    filename  = os.path.basename(filepath)
    file_data = open(filepath, 'rb').read()
    file_size = len(file_data)

    print(f"\n[CLIENT] Uploading  : {filename}")
    print(f"[CLIENT] Size       : {file_size} bytes")
    print(f"[CLIENT] Convert to : {target_format}")

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations('certs/server.crt')

    start = time.time()

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw:
            conn = ctx.wrap_socket(raw, server_hostname=MASTER_HOST)
            conn.connect((MASTER_HOST, MASTER_PORT))
            print(f"[CLIENT] Connected to master (SSL ✓)")

            # Send file
            h       = json.dumps({
                'filename' : filename,
                'format'   : target_format
            }).encode()
            payload = h + b'\n' + file_data
            send_message(conn, MSG_UPLOAD_REQUEST, payload)
            print(f"[CLIENT] File sent → waiting for conversion...")

            # Get result
            msg_type, result_payload = recv_message(conn)

    except ssl.SSLError as e:
        print(f"[SSL ERROR] {e}")
        return None, None
    except Exception as e:
        print(f"[ERROR] {e}")
        return None, None

    elapsed = time.time() - start

    if msg_type == MSG_DOWNLOAD_RESPONSE:
        sep           = result_payload.index(b'\n')
        result_header = json.loads(result_payload[:sep])
        result_data   = result_payload[sep+1:]
        out_filename  = result_header['filename']

        os.makedirs('converted', exist_ok=True)
        out_path = os.path.join('converted', out_filename)
        with open(out_path, 'wb') as f:
            f.write(result_data)

        print(f"[CLIENT] ✅ Done in {elapsed:.3f}s")
        print(f"[CLIENT] Saved as  : {out_path}")
        print(f"[CLIENT] Output size: {len(result_data)} bytes")
        return out_path, elapsed

    elif msg_type == MSG_ERROR:
        print(f"[CLIENT] ❌ Error: {result_payload.decode()}")
        return None, None

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("\nUsage: python client.py <filepath> <target_format>")
        print("\nSupported conversions:")
        print("  PDF  → txt")
        print("  JPG  → png, pdf, grayscale")
        print("  PNG  → jpg, pdf, grayscale")
        print("  TXT  → pdf")
        print("\nExamples:")
        print("  python client.py document.pdf txt")
        print("  python client.py photo.jpg png")
        print("  python client.py image.png pdf")
        print("  python client.py notes.txt pdf")
        sys.exit(1)

    upload_and_convert(sys.argv[1], sys.argv[2])