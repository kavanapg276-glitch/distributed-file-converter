# Distributed File Conversion Service

## Problem Statement
Traditional file conversion is done locally on each machine,
which is inefficient for multiple users. This project solves
this by building a distributed backend where clients send files
over a secure SSL/TLS encrypted TCP network to a master server.
The master schedules jobs to worker nodes which convert the files
and return results to clients.

## Objectives
- Transfer files securely over TCP using SSL/TLS
- Support multiple concurrent clients using threading
- Distribute conversion jobs across multiple worker nodes
- Analyze performance across different file sizes and client loads

## Architecture
[Client Laptop] ──SSL TCP Port 9000──► [Master Server]
│
┌───────────────┴──────────────┐
▼                              ▼
[Worker Node 1]             [Worker Node 2]
Convert File                Convert File
│                              │
└───────────────┬──────────────┘
▼
Result returned to Client
## Protocol Design
Custom binary protocol over raw TCP socket:
[4 bytes: message_type][4 bytes: payload_length][N bytes: payload]
Message Types:
- 0x01 UPLOAD_REQUEST    (client → master)
- 0x02 JOB_ASSIGNED      (master → worker)
- 0x03 JOB_RESULT        (worker → master)
- 0x04 DOWNLOAD_RESPONSE (master → client)
- 0x05 ERROR

## Supported File Conversions
| Input | Output       |
|-------|-------------|
| PDF   | TXT         |
| JPG   | PNG, PDF, Grayscale |
| PNG   | JPG, PDF, Grayscale |
| TXT   | PDF         |

## Setup Instructions
### Install dependencies
pip install Pillow pymupdf reportlab matplotlib

### Generate SSL Certificate
openssl req -x509 -newkey rsa:2048 -keyout certs/server.key \
-out certs/server.crt -days 365 -nodes -subj "/CN=localhost"

## How to Run (Single Machine)
Terminal 1: python master_server.py
Terminal 2: python worker_node.py 1
Terminal 3: python worker_node.py 2
Terminal 4: python client.py test.pdf txt

## How to Run (Two Machines)
On Server Laptop - run master and workers
On Client Laptop - change MASTER_HOST to server IP in client.py and benchmark.py

## Conversion Examples
python client.py test.pdf txt
python client.py test.jpg png
python client.py test.png jpg
python client.py test.png pdf
python client.py test.txt pdf
python client.py test.jpg grayscale

## Performance Results
### Response Time vs File Size
| File Size | Time  |
|-----------|-------|
| 1 KB      | 0.022s |
| 10 KB     | 0.012s |
| 100 KB    | 0.011s |
| 500 KB    | 0.038s |
| 1 MB      | 0.051s |

### Throughput vs Concurrent Clients
| Clients | Throughput   | Success |
|---------|-------------|---------|
| 1       | 29.6 j/sec  | 1/1    |
| 3       | 163.1 j/sec | 3/3    |
| 5       | 179.1 j/sec | 5/5    |
| 10      | 257.6 j/sec | 10/10  |
| 20      | 268.4 j/sec | 20/20  |

## Edge Cases Handled
- Wrong file format → error returned to client
- Empty file upload → handled gracefully
- Abrupt client disconnection → server continues running
- 20 concurrent clients → all handled successfully
- Large 1MB file → transferred and converted correctly
- SSL handshake failure → caught and logged separately
- Job timeout → client gets error after 60 seconds

## GitHub
https://github.com/kavanapg276-glitch/distributed-file-converter