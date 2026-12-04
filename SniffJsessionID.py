"""监听发往尼普顿服务端的 HTTP 请求并逐个输出 JSESSIONID。"""

import re
import sys

from scapy.all import IP, TCP, Raw, sniff
from scapy.sessions import TCPSession


SERVER_IP = "120.76.248.168"
JSESSIONID_RE = re.compile(rb"(?:^|[;\s])JSESSIONID\s*=\s*([^;\s,]+)", re.IGNORECASE)


def handle_packet(packet):
    """处理 TCP 重组后的载荷，仅打印与目标服务器通信中的 JSESSIONID。"""
    if IP not in packet or TCP not in packet or Raw not in packet:
        return
    if packet[IP].src != SERVER_IP and packet[IP].dst != SERVER_IP:
        return

    for match in JSESSIONID_RE.finditer(bytes(packet[Raw].load)):
        value = match.group(1).decode("ascii", errors="ignore").strip('"\'')
        if value:
            print(value, flush=True)


def main():
    try:
        print("开始解析 jsessionid ...")
        sniff(
            filter=f"host {SERVER_IP} and tcp",
            prn=handle_packet,
            store=False,
            session=TCPSession,
        )
    except KeyboardInterrupt:
        return
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
