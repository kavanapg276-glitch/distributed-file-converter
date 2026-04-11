import threading, time, os, socket, ssl, json
from protocol import (send_message, recv_message,
                      MSG_UPLOAD_REQUEST, MSG_DOWNLOAD_RESPONSE)

MASTER_HOST = 'localhost'
MASTER_PORT = 9000

def create_test_file(size_bytes, filename):
    with open(filename, 'wb') as f:
        f.write(b'Hello this is test content. ' * (size_bytes // 28 + 1))

def single_upload(filepath, fmt, results, idx):
    filename  = os.path.basename(filepath)
    file_data = open(filepath, 'rb').read()

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations('certs/server.crt')

    start = time.time()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw:
            conn    = ctx.wrap_socket(raw, server_hostname=MASTER_HOST)
            conn.connect((MASTER_HOST, MASTER_PORT))
            h       = json.dumps({'filename': filename, 'format': fmt}).encode()
            payload = h + b'\n' + file_data
            send_message(conn, MSG_UPLOAD_REQUEST, payload)
            msg_type, _ = recv_message(conn)
        elapsed      = time.time() - start
        results[idx] = elapsed if msg_type == MSG_DOWNLOAD_RESPONSE else None
    except Exception as e:
        results[idx] = None

def run_benchmark():
    print("\n" + "=" * 55)
    print("    DISTRIBUTED FILE CONVERSION - BENCHMARK")
    print("=" * 55)

    os.makedirs('test_files', exist_ok=True)

    # ── TEST 1: Response Time vs File Size ────────────────────
    print("\n📊 TEST 1: Response Time vs File Size (1 client)")
    print("-" * 45)

    sizes  = [1024, 10*1024, 100*1024, 500*1024, 1024*1024]
    labels = ['1 KB', '10 KB', '100 KB', '500 KB', '1 MB']

    for size, label in zip(sizes, labels):
        fname = f'test_files/test_{label.replace(" ","")}.txt'
        create_test_file(size, fname)
        results = [None]
        single_upload(fname, 'pdf', results, 0)
        if results[0] is not None:
            print(f"  {label:>8} : {results[0]:.3f}s")
        else:
            print(f"  {label:>8} : FAILED")

    # ── TEST 2: Concurrent Clients ────────────────────────────
    print("\n📊 TEST 2: Throughput vs Concurrent Clients")
    print("-" * 45)

    fname = 'test_files/test_10KB.txt'
    create_test_file(10*1024, fname)

    for n in [1, 3, 5, 10, 20]:
        results = [None] * n
        threads = [
            threading.Thread(
                target=single_upload,
                args=(fname, 'pdf', results, i)
            ) for i in range(n)
        ]
        start = time.time()
        for t in threads: t.start()
        for t in threads: t.join()
        total     = time.time() - start
        success   = sum(1 for r in results if r is not None)
        throughput = success / total if total > 0 else 0
        avg_time  = sum(r for r in results if r) / success if success > 0 else 0

        print(f"  {n:>3} clients : {total:.3f}s total | "
              f"{throughput:.1f} jobs/sec | "
              f"avg {avg_time:.3f}s | "
              f"{success}/{n} OK")

    # ── TEST 3: File Size vs Throughput ───────────────────────
    print("\n📊 TEST 3: Performance vs File Size (5 concurrent clients)")
    print("-" * 45)

    for size, label in zip(sizes[:4], labels[:4]):
        fname   = f'test_files/test_{label.replace(" ","")}.txt'
        n       = 5
        results = [None] * n
        threads = [
            threading.Thread(
                target=single_upload,
                args=(fname, 'pdf', results, i)
            ) for i in range(n)
        ]
        start = time.time()
        for t in threads: t.start()
        for t in threads: t.join()
        total   = time.time() - start
        success = sum(1 for r in results if r is not None)
        print(f"  {label:>8} : {total:.3f}s | {success}/{n} OK")

    print("\n" + "=" * 55)
    print("✅ Benchmark Complete")
    print("=" * 55)

if __name__ == '__main__':
    run_benchmark()