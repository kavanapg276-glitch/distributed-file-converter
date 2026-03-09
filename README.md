# Distributed File Conversion Service

## Overview
A distributed system where clients upload files over SSL/TLS TCP sockets.
A master server schedules conversion jobs to worker nodes.
Workers convert files and return results to clients.

## Architecture
Client → (SSL TCP :9000) → Master Server → Job Queue → Worker Nodes
                                        ← Result ←

## Setup
pip install Pillow pymupdf
openssl req -x509 -newkey rsa:2048 -keyout certs/server.key -out certs/server.crt -days 365 -nodes -subj "/CN=localhost"

## Run
Terminal 1: python master_server.py
Terminal 2: python worker_node.py 1
Terminal 3: python worker_node.py 2
Terminal 4: python client.py <file> <format>

## Supported Formats
- grayscale  (PNG/JPG → grayscale PNG)
- txt        (PDF → text)
- resize     (image → 50% size)
- uppercase  (TXT → uppercase TXT)

## Protocol
Binary: [4-byte msg_type][4-byte length][payload]
Payload: JSON header + newline + binary file data