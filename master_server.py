import socket, ssl, threading, queue, uuid, time, json, os
from protocol import send_message, recv_message
from protocol import MSG_UPLOAD_REQUEST, MSG_DOWNLOAD_RESPONSE, MSG_JOB_ASSIGNED, MSG_JOB_RESULT, MSG_ERROR

# ---------- Shared State ----------
job_queue   = queue.Queue()          # Jobs waiting for a worker
job_results = {}                     # job_id -> result bytes
job_events  = {}                     # job_id -> threading.Event
results_lock = threading.Lock()

CLIENT_PORT = 9000   # Clients connect here
WORKER_PORT = 9001   # Workers connect here

# ---------- Client Handler ----------
def handle_client(conn, addr):
    print(f"[CLIENT] Connected: {addr}")
    try:
        msg_type, payload = recv_message(conn)
        if msg_type != MSG_UPLOAD_REQUEST:
            send_message(conn, MSG_ERROR, b'Expected upload request')
            return

        # Payload format: JSON header + \n + file bytes
        sep = payload.index(b'\n')
        header = json.loads(payload[:sep])
        file_data = payload[sep+1:]

        filename      = header['filename']
        target_format = header['format']
        job_id        = str(uuid.uuid4())

        print(f"[CLIENT] Job {job_id[:8]} | File: {filename} | Format: {target_format} | Size: {len(file_data)} bytes")

        # Register event so we can wait for result
        event = threading.Event()
        with results_lock:
            job_events[job_id] = event

        # Push job to queue for workers
        job_queue.put({
            'job_id': job_id,
            'filename': filename,
            'format': target_format,
            'data': file_data
        })

        print(f"[MASTER] Job {job_id[:8]} queued. Waiting for worker...")

        # Wait up to 60 seconds for worker to finish
        finished = event.wait(timeout=60)

        if not finished:
            send_message(conn, MSG_ERROR, b'Job timed out')
            return

        with results_lock:
            result = job_results.pop(job_id, None)

        if result is None:
            send_message(conn, MSG_ERROR, b'No result found')
            return

        send_message(conn, MSG_DOWNLOAD_RESPONSE, result)
        print(f"[CLIENT] Job {job_id[:8]} done. Sent {len(result)} bytes back.")

    except Exception as e:
        print(f"[CLIENT ERROR] {addr}: {e}")
        try:
            send_message(conn, MSG_ERROR, str(e).encode())
        except:
            pass
    finally:
        conn.close()

# ---------- Worker Handler ----------
def handle_worker(conn, addr):
    print(f"[WORKER] Connected: {addr}")
    try:
        while True:
            # Get a job from the queue (block until available)
            try:
                job = job_queue.get(timeout=30)
            except queue.Empty:
                break  # No jobs, worker can reconnect later

            job_id   = job['job_id']
            filename = job['filename']
            fmt      = job['format']
            data     = job['data']

            print(f"[MASTER→WORKER] Sending job {job_id[:8]} to worker {addr}")

            # Send job to worker
            header  = json.dumps({'job_id': job_id, 'filename': filename, 'format': fmt}).encode()
            payload = header + b'\n' + data
            send_message(conn, MSG_JOB_ASSIGNED, payload)

            # Wait for result from worker
            msg_type, result_payload = recv_message(conn)
            if msg_type == MSG_JOB_RESULT:
                with results_lock:
                    job_results[job_id] = result_payload
                    if job_id in job_events:
                        job_events[job_id].set()
                print(f"[WORKER] Job {job_id[:8]} result received ({len(result_payload)} bytes)")
            else:
                print(f"[WORKER ERROR] Unexpected msg type {msg_type}")
                with results_lock:
                    if job_id in job_events:
                        job_events[job_id].set()

    except Exception as e:
        print(f"[WORKER ERROR] {addr}: {e}")
    finally:
        conn.close()
        print(f"[WORKER] Disconnected: {addr}")

# ---------- Start Servers ----------
def start_client_server(ssl_context):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(('0.0.0.0', CLIENT_PORT))
        s.listen(20)
        print(f"[MASTER] Listening for CLIENTS on port {CLIENT_PORT} (SSL)")
        with ssl_context.wrap_socket(s, server_side=True) as ssl_sock:
            while True:
                conn, addr = ssl_sock.accept()
                threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()

def start_worker_server(ssl_context):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(('0.0.0.0', WORKER_PORT))
        s.listen(10)
        print(f"[MASTER] Listening for WORKERS on port {WORKER_PORT} (SSL)")
        with ssl_context.wrap_socket(s, server_side=True) as ssl_sock:
            while True:
                conn, addr = ssl_sock.accept()
                threading.Thread(target=handle_worker, args=(conn, addr), daemon=True).start()

if __name__ == '__main__':
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain('certs/server.crt', 'certs/server.key')

    # Start both servers in parallel threads
    t1 = threading.Thread(target=start_client_server, args=(ctx,), daemon=True)
    t2 = threading.Thread(target=start_worker_server, args=(ctx,), daemon=True)
    t1.start()
    t2.start()
    print("[MASTER] Server running. Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[MASTER] Shutting down.")