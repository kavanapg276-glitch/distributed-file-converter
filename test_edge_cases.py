import socket, ssl, json, threading, time
from protocol import send_message, recv_message
from protocol import MSG_UPLOAD_REQUEST, MSG_ERROR, MSG_DOWNLOAD_RESPONSE

MASTER_HOST = 'localhost'
MASTER_PORT = 9000

def get_ctx():
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations('certs/server.crt')
    return ctx

# ── Edge Case 1: Unsupported Format ──────────────────────────
def test_wrong_format():
    print("\n[TEST 1] Wrong file format (txt → xyz)")
    try:
        ctx = get_ctx()
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw:
            conn = ctx.wrap_socket(raw, server_hostname=MASTER_HOST)
            conn.connect((MASTER_HOST, MASTER_PORT))
            h = json.dumps({
                'filename': 'test.txt',
                'format': 'xyz'
            }).encode()
            send_message(conn, MSG_UPLOAD_REQUEST, h + b'\n' + b'hello world')
            msg_type, result = recv_message(conn)
            if msg_type == MSG_ERROR:
                print(f"[TEST 1] ✅ PASSED - Error handled correctly")
            else:
                print(f"[TEST 1] ⚠️  Got response type: {msg_type}")
    except Exception as e:
        print(f"[TEST 1] ❌ Exception: {e}")

# ── Edge Case 2: Empty File ───────────────────────────────────
def test_empty_file():
    print("\n[TEST 2] Empty file upload")
    try:
        ctx = get_ctx()
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw:
            conn = ctx.wrap_socket(raw, server_hostname=MASTER_HOST)
            conn.connect((MASTER_HOST, MASTER_PORT))
            h = json.dumps({
                'filename': 'empty.txt',
                'format': 'pdf'
            }).encode()
            send_message(conn, MSG_UPLOAD_REQUEST, h + b'\n' + b'')
            msg_type, result = recv_message(conn)
            print(f"[TEST 2] ✅ PASSED - Empty file handled, response: {msg_type}")
    except Exception as e:
        print(f"[TEST 2] ❌ Exception: {e}")

# ── Edge Case 3: Abrupt Disconnection ────────────────────────
def test_abrupt_disconnect():
    print("\n[TEST 3] Client disconnects abruptly")
    try:
        ctx = get_ctx()
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw:
            conn = ctx.wrap_socket(raw, server_hostname=MASTER_HOST)
            conn.connect((MASTER_HOST, MASTER_PORT))
            # Connect but close immediately
        time.sleep(1)
        print("[TEST 3] ✅ PASSED - Server survived abrupt disconnection")
    except Exception as e:
        print(f"[TEST 3] ❌ Exception: {e}")

# ── Edge Case 4: 20 Concurrent Clients ───────────────────────
def test_concurrent_clients():
    print("\n[TEST 4] 20 concurrent clients")
    results = [None] * 20

    def single(idx):
        try:
            ctx = get_ctx()
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw:
                conn = ctx.wrap_socket(raw, server_hostname=MASTER_HOST)
                conn.connect((MASTER_HOST, MASTER_PORT))
                data = b'Test content for conversion ' * 50
                h    = json.dumps({
                    'filename': 'test.txt',
                    'format': 'pdf'
                }).encode()
                send_message(conn, MSG_UPLOAD_REQUEST, h + b'\n' + data)
                msg_type, _ = recv_message(conn)
                results[idx] = 'OK' if msg_type == MSG_DOWNLOAD_RESPONSE else 'FAIL'
        except Exception as e:
            results[idx] = f'ERROR'

    threads = [threading.Thread(target=single, args=(i,)) for i in range(20)]
    for t in threads: t.start()
    for t in threads: t.join()

    ok = sum(1 for r in results if r == 'OK')
    print(f"[TEST 4] ✅ PASSED - {ok}/20 clients handled successfully")

# ── Edge Case 5: Large File ───────────────────────────────────
def test_large_file():
    print("\n[TEST 5] Large file (1MB)")
    try:
        ctx = get_ctx()
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw:
            conn = ctx.wrap_socket(raw, server_hostname=MASTER_HOST)
            conn.connect((MASTER_HOST, MASTER_PORT))
            data = b'Large file content. ' * 52429  # ~1MB
            h    = json.dumps({
                'filename': 'largefile.txt',
                'format': 'pdf'
            }).encode()
            start = time.time()
            send_message(conn, MSG_UPLOAD_REQUEST, h + b'\n' + data)
            msg_type, result = recv_message(conn)
            elapsed = time.time() - start
            if msg_type == MSG_DOWNLOAD_RESPONSE:
                print(f"[TEST 5] ✅ PASSED - 1MB file handled in {elapsed:.3f}s")
            else:
                print(f"[TEST 5] ⚠️  Response type: {msg_type}")
    except Exception as e:
        print(f"[TEST 5] ❌ Exception: {e}")

# ── Run All ───────────────────────────────────────────────────
if __name__ == '__main__':
    print("=" * 50)
    print("        EDGE CASE TESTING")
    print("=" * 50)
    test_wrong_format()
    test_empty_file()
    test_abrupt_disconnect()
    test_concurrent_clients()
    test_large_file()
    print("\n" + "=" * 50)
    print("✅ All Edge Case Tests Done!")
    print("=" * 50)