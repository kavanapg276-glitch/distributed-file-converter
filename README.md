# Distributed File Conversion Service

## Problem Statement
Clients need to convert files between formats over a network.
Instead of converting locally, files are sent to a distributed
backend where worker nodes handle conversion jobs and return
results — all secured with SSL/TLS encryption.

## Architecture
Client] ──SSL TCP:9000──► [Master Server] ──► [Job Queue]
│
┌─────────────┴─────────────┐
▼                           ▼
[Worker Node 1]           [Worker Node 2]
Convert File              Convert File
## Protocol Design
Binary protocol over TCP:
[4 bytes: message_type][4 bytes: payload_length][N bytes: payload]

Message Types:
- 0x01 UPLOAD_REQUEST   (client → master)
- 0x02 JOB_ASSIGNED     (master → worker)
- 0x03 JOB_RESULT       (worker → master)
- 0x04 DOWNLOAD_RESPONSE(master → client)
- 0x05 ERROR

## Supported Conversions
| Input | Output |
|-------|--------|
| PDF   | TXT    |
| JPG   | PNG, PDF, Grayscale |
| PNG   | JPG, PDF, Grayscale |
| TXT   | PDF    |

## Setup
pip install Pillow pymupdf reportlab

## Generate SSL Certificate
openssl req -x509 -newkey rsa:2048 -keyout certs/server.key \
-out certs/server.crt -days 365 -nodes -subj "/CN=localhost"

## How to Run
Terminal 1: python master_server.py
Terminal 2: python worker_node.py 1
Terminal 3: python worker_node.py 2
Terminal 4: python client.py <file> <format>

## Examples
python client.py document.pdf txt
python client.py photo.jpg png
python client.py image.png pdf
python client.py notes.txt pdf

## Performance Results
Run: python benchmark.py
- Response time vs file size (1KB to 1MB)
- Throughput vs concurrent clients (1 to 20)
- Performance vs file size with 5 concurrent clients