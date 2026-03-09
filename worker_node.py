import socket, ssl, json, sys, time
from protocol import send_message, recv_message
from protocol import MSG_JOB_ASSIGNED, MSG_JOB_RESULT
from converter import convert_file

MASTER_HOST = 'localhost'
MASTER_PORT = 9001  # Worker port on master

def run_worker(worker_id):
    print(f"[WORKER-{worker_id}] Starting...")

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations('certs/server.crt')  # Trust our self-signed cert

    while True:  # Auto-reconnect loop
        try:
            raw_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            conn = ctx.wrap_socket(raw_sock, server_hostname=MASTER_HOST)
            conn.connect((MASTER_HOST, MASTER_PORT))
            print(f"[WORKER-{worker_id}] Connected to master (SSL ✓)")

            while True:
                # Wait for a job
                msg_type, payload = recv_message(conn)
                if msg_type is None:
                    print(f"[WORKER-{worker_id}] Master disconnected.")
                    break

                if msg_type != MSG_JOB_ASSIGNED:
                    continue

                # Parse job
                sep    = payload.index(b'\n')
                header = json.loads(payload[:sep])
                data   = payload[sep+1:]

                job_id   = header['job_id']
                filename = header['filename']
                fmt      = header['format']

                print(f"[WORKER-{worker_id}] Processing job {job_id[:8]} | {filename} → {fmt}")

                try:
                    result_data, out_filename = convert_file(filename, data, fmt)
                    # Send result: JSON header + \n + converted bytes
                    result_header = json.dumps({'job_id': job_id, 'filename': out_filename}).encode()
                    result_payload = result_header + b'\n' + result_data
                    send_message(conn, MSG_JOB_RESULT, result_payload)
                    print(f"[WORKER-{worker_id}] Job {job_id[:8]} done ✓")
                except Exception as e:
                    print(f"[WORKER-{worker_id}] Conversion error: {e}")
                    send_message(conn, MSG_JOB_RESULT, b'ERROR\n' + str(e).encode())

        except Exception as e:
            print(f"[WORKER-{worker_id}] Connection error: {e}. Retrying in 3s...")
            time.sleep(3)

if __name__ == '__main__':
    worker_id = sys.argv[1] if len(sys.argv) > 1 else '1'
    run_worker(worker_id)