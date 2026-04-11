import socket, ssl, json, sys, time
from protocol import (send_message, recv_message,
                      MSG_JOB_ASSIGNED, MSG_JOB_RESULT)
from converter import convert_file

MASTER_HOST = 'localhost'
MASTER_PORT = 9001

def run_worker(worker_id):
    print(f"[WORKER-{worker_id}] Starting...")

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations('certs/server.crt')

    while True:
        try:
            raw  = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            conn = ctx.wrap_socket(raw, server_hostname=MASTER_HOST)
            conn.connect((MASTER_HOST, MASTER_PORT))
            print(f"[WORKER-{worker_id}] Connected to master (SSL ✓)")

            while True:
                msg_type, payload = recv_message(conn)

                if msg_type is None:
                    print(f"[WORKER-{worker_id}] Master disconnected")
                    break

                if msg_type != MSG_JOB_ASSIGNED:
                    continue

                # Parse job
                sep      = payload.index(b'\n')
                header   = json.loads(payload[:sep])
                data     = payload[sep+1:]

                job_id   = header['job_id']
                filename = header['filename']
                fmt      = header['format']

                print(f"[WORKER-{worker_id}] Job {job_id[:8]}")
                print(f"              File   : {filename}")
                print(f"              Format : {fmt}")
                print(f"              Size   : {len(data)} bytes")

                try:
                    # Do the actual conversion
                    start        = time.time()
                    result_data, out_filename = convert_file(filename, data, fmt)
                    elapsed      = time.time() - start

                    print(f"[WORKER-{worker_id}] Converted in {elapsed:.3f}s → {out_filename}")

                    # Send result back
                    rh      = json.dumps({
                        'job_id'   : job_id,
                        'filename' : out_filename
                    }).encode()
                    result  = rh + b'\n' + result_data
                    send_message(conn, MSG_JOB_RESULT, result)

                except Exception as e:
                    print(f"[WORKER-{worker_id}] Conversion error: {e}")
                    err = json.dumps({'job_id': job_id, 'filename': 'error.txt'}).encode()
                    send_message(conn, MSG_JOB_RESULT, err + b'\n' + str(e).encode())

        except ssl.SSLError as e:
            print(f"[WORKER-{worker_id}] SSL Error: {e}")
            time.sleep(3)
        except Exception as e:
            print(f"[WORKER-{worker_id}] Error: {e}. Reconnecting in 3s...")
            time.sleep(3)

if __name__ == '__main__':
    worker_id = sys.argv[1] if len(sys.argv) > 1 else '1'
    run_worker(worker_id)