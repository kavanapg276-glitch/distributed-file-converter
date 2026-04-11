import socket, ssl, threading, queue
import uuid, time, json, os
from protocol import (send_message, recv_message,
                      MSG_UPLOAD_REQUEST, MSG_DOWNLOAD_RESPONSE,
                      MSG_JOB_ASSIGNED, MSG_JOB_RESULT, MSG_ERROR)

# ── Shared State ──────────────────────────────────────────────
job_queue    = queue.Queue()
job_results  = {}
job_events   = {}
results_lock = threading.Lock()

CLIENT_PORT  = 9000
WORKER_PORT  = 9001

# ── Client Handler ────────────────────────────────────────────
def handle_client(conn, addr):
    print(f"\n[CLIENT] Connected: {addr}")
    try:
        msg_type, payload = recv_message(conn)

        if msg_type != MSG_UPLOAD_REQUEST:
            send_message(conn, MSG_ERROR, b'Expected upload request')
            return

        # Parse header and file data
        sep       = payload.index(b'\n')
        header    = json.loads(payload[:sep])
        file_data = payload[sep+1:]

        filename      = header['filename']
        target_format = header['format']
        file_size     = len(file_data)
        job_id        = str(uuid.uuid4())

        print(f"[CLIENT] Job {job_id[:8]}")
        print(f"         File     : {filename}")
        print(f"         Format   : {target_format}")
        print(f"         Size     : {file_size} bytes")

        # Register event
        event = threading.Event()
        with results_lock:
            job_events[job_id] = event

        # Add to job queue
        job_queue.put({
            'job_id'   : job_id,
            'filename' : filename,
            'format'   : target_format,
            'data'     : file_data
        })

        print(f"[MASTER] Job {job_id[:8]} queued → waiting for worker...")

        # Wait for worker to finish (60 sec timeout)
        finished = event.wait(timeout=60)

        if not finished:
            send_message(conn, MSG_ERROR, b'Job timed out - no worker available')
            return

        with results_lock:
            result = job_results.pop(job_id, None)
            job_events.pop(job_id, None)

        if result is None:
            send_message(conn, MSG_ERROR, b'No result found')
            return

        send_message(conn, MSG_DOWNLOAD_RESPONSE, result)
        print(f"[CLIENT] Job {job_id[:8]} complete → sent {len(result)} bytes")

    except ssl.SSLError as e:
        print(f"[SSL ERROR] {addr}: {e}")
    except Exception as e:
        print(f"[CLIENT ERROR] {addr}: {e}")
        try:
            send_message(conn, MSG_ERROR, str(e).encode())
        except:
            pass
    finally:
        conn.close()
        print(f"[CLIENT] Disconnected: {addr}")

# ── Worker Handler ────────────────────────────────────────────
def handle_worker(conn, addr):
    print(f"[WORKER] Connected: {addr}")
    try:
        while True:
            try:
                job = job_queue.get(timeout=30)
            except queue.Empty:
                break

            job_id   = job['job_id']
            filename = job['filename']
            fmt      = job['format']
            data     = job['data']

            print(f"[MASTER→WORKER] Job {job_id[:8]} → {addr}")

            # Send job to worker
            h       = json.dumps({
                'job_id'   : job_id,
                'filename' : filename,
                'format'   : fmt
            }).encode()
            payload = h + b'\n' + data
            send_message(conn, MSG_JOB_ASSIGNED, payload)

            # Get result from worker
            msg_type, result_payload = recv_message(conn)

            if msg_type == MSG_JOB_RESULT:
                with results_lock:
                    job_results[job_id] = result_payload
                    if job_id in job_events:
                        job_events[job_id].set()
                print(f"[WORKER] Job {job_id[:8]} done → {len(result_payload)} bytes")
            else:
                print(f"[WORKER ERROR] Unexpected response")
                with results_lock:
                    if job_id in job_events:
                        job_events[job_id].set()

    except ssl.SSLError as e:
        print(f"[SSL ERROR] Worker {addr}: {e}")
    except Exception as e:
        print(f"[WORKER ERROR] {addr}: {e}")
    finally:
        conn.close()
        print(f"[WORKER] Disconnected: {addr}")

# ── Client Server ─────────────────────────────────────────────
def start_client_server(ctx):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(('0.0.0.0', CLIENT_PORT))
        s.listen(20)
        print(f"[MASTER] Clients  → port {CLIENT_PORT} (SSL/TLS)")
        with ctx.wrap_socket(s, server_side=True) as ss:
            while True:
                conn, addr = ss.accept()
                threading.Thread(
                    target=handle_client,
                    args=(conn, addr),
                    daemon=True
                ).start()

# ── Worker Server ─────────────────────────────────────────────
def start_worker_server(ctx):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(('0.0.0.0', WORKER_PORT))
        s.listen(10)
        print(f"[MASTER] Workers  → port {WORKER_PORT} (SSL/TLS)")
        with ctx.wrap_socket(s, server_side=True) as ss:
            while True:
                conn, addr = ss.accept()
                threading.Thread(
                    target=handle_worker,
                    args=(conn, addr),
                    daemon=True
                ).start()

# ── Main ──────────────────────────────────────────────────────
if __name__ == '__main__':
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain('certs/server.crt', 'certs/server.key')

    print("=" * 45)
    print("   DISTRIBUTED FILE CONVERSION SERVICE")
    print("         Master Server Starting")
    print("=" * 45)

    t1 = threading.Thread(target=start_client_server, args=(ctx,), daemon=True)
    t2 = threading.Thread(target=start_worker_server, args=(ctx,), daemon=True)
    t1.start()
    t2.start()

    print("[MASTER] Running. Press Ctrl+C to stop.\n")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[MASTER] Shutting down.")