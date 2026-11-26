import argparse
from collections import Counter
from pathlib import Path
import struct


def packets(data):
    offset = 0
    link_types = []
    while offset < len(data):
        if len(data) - offset < 12:
            raise ValueError('Bloco truncado')
        kind, length = struct.unpack_from('<II', data, offset)
        if length < 12 or length % 4 or offset + length > len(data):
            raise ValueError('Comprimento inválido')
        if struct.unpack_from('<I', data, offset + length - 4)[0] != length:
            raise ValueError('Rodapé inválido')
        body = data[offset + 8:offset + length - 4]
        if kind == 0x0a0d0d0a:
            if body[:4] != bytes.fromhex('4d 3c 2b 1a'):
                raise ValueError('Captura não está em little endian')
            link_types.clear()
        elif kind == 1:
            link_types.append(struct.unpack_from('<H', body)[0])
        elif kind == 6 and len(body) >= 20:
            interface, high, low, captured = struct.unpack_from('<IIII', body)
            if link_types[interface] == 249 and captured <= len(body) - 20 and captured >= 27:
                yield (high << 32) | low, body[20:20 + captured]
        offset += length


def feature_writes(data):
    for timestamp, packet in packets(data):
        header = struct.unpack_from('<H', packet)[0]
        if not 27 <= header <= len(packet) or packet[16] & 1:
            continue
        payload = packet[header:]
        if len(payload) == 72 and payload[:8] == bytes.fromhex('21 09 00 03 00 00 40 00'):
            address = struct.unpack_from('<H', packet, 19)[0]
            yield timestamp, address, payload[8:]


def main():
    parser = argparse.ArgumentParser(description='Lê relatórios Feature de uma captura USBPcap.')
    parser.add_argument('capture', type=Path)
    options = parser.parse_args()
    reports = list(feature_writes(options.capture.read_bytes()))
    first = reports[0][0] if reports else 0
    counts = Counter()
    for timestamp, address, data in reports:
        kind = 'cores' if data[::4] == bytes([128] * 16) else data[:2].hex()
        counts[kind] += 1
        print(f'{(timestamp-first)/1000:8.1f} ms USB {address:3} {kind:5} {data.hex()}')
    print(dict(counts))


if __name__ == '__main__':
    main()
