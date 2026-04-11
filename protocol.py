import struct

# Message Types
MSG_UPLOAD_REQUEST    = 0x01
MSG_JOB_ASSIGNED      = 0x02
MSG_JOB_RESULT        = 0x03
MSG_DOWNLOAD_RESPONSE = 0x04
MSG_ERROR             = 0x05

def send_message(sock, msg_type, payload: bytes):
    """
    Send message over socket
    Format: [4 bytes msg_type][4 bytes length][payload]
    """
    header = struct.pack('!II', msg_type, len(payload))
    sock.sendall(header + payload)

def recv_message(sock):
    """
    Receive message from socket
    Returns: (msg_type, payload)
    """
    raw = _recv_exact(sock, 8)
    if not raw:
        return None, None
    msg_type, length = struct.unpack('!II', raw)
    payload = _recv_exact(sock, length)
    return msg_type, payload

def _recv_exact(sock, n):
    """Read exactly n bytes — handles partial reads"""
    data = b''
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:
            return None
        data += chunk
    return data