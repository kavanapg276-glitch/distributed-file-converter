import socket, ssl, json, os, sys, time
from protocol import send_message, recv_message
from protocol import MSG_UPLOAD_REQUEST, MSG_DOWNLOAD_RESPONSE, MSG_ERROR

MASTER_HOST = 'localhost'
MASTER_PORT = 9000

def upload_and_convert(filepath: str, target_format: str):
    if not os.path.exists(filepath):
        print(f"[ERROR] File not found: {filepath}")
        return

    filename = os.path.basename(filepath)
    with open(filepath, 'rb') as f:
        file_data = f.read()

    print(f"[CLIENT] Uploading {filename} ({len(file_data)} bytes) for '{target_format}' conversion...")

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations('certs/server.crt')

    start = time.time()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw_sock:
        conn = ctx.wrap_socket(raw_sock, server_hostname=MASTER_HOST)
        conn.connect((MASTER_HOST, MASTER_PORT))
        print(f"[CLIENT] Connected to master (SSL ✓)")

        # Build payload: JSON header + \n + file bytes
        header  = json.dumps({'filename': filename, 'format': target_format}).encode()
        payload = header + b'\n' + file_data
        send_message(conn, MSG_UPLOAD_REQUEST, payload)

        # Wait for response
        msg_type, result_payload = recv_message(conn)

    elapsed = time.time() - start

    if msg_type == MSG_DOWNLOAD_RESPONSE:
        # Parse result header
        sep           = result_payload.index(b'\n')
        result_header = json.loads(result_payload[:sep])
        result_data   = result_payload[sep+1:]
        out_filename  = result_header['filename']

        os.makedirs('converted', exist_ok=True)
        out_path = os.path.join('converted', out_filename)
        with open(out_path, 'wb') as f:
            f.write(result_data)

        print(f"[CLIENT] ✅ Done in {elapsed:.2f}s → saved as: {out_path}")
    elif msg_type == MSG_ERROR:
        print(f"[CLIENT] ❌ Server error: {result_payload.decode()}")
    else:
        print(f"[CLIENT] ❌ Unexpected response type: {msg_type}")

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: python client.py <filepath> <format>")
        print("Formats: grayscale | txt | resize | uppercase")
        print("Example: python client.py photo.jpg grayscale")
        sys.exit(1)

    upload_and_convert(sys.argv[1], sys.argv[2])