"""AutoNipudun —— 直接为指定设备端口开启充电。

与 AutoNipudun.py 的差异：
  1. dev_addr / dev_port / cookie_jsessionid 全部来自运行参数（命令行）；
  2. 不再校验 target_date，程序启动后立即发送充电请求。

用法：
  python src/anpd.py --dev_addr 8612345678901 --dev_port 01 --cookie_jsessionid ABC123...
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

import requests


def GetCurrentTime(hours: int) -> str:
    tz = timezone(timedelta(hours=hours))
    return datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S")


def BeginCharge(dev_addr: str, dev_port: str, cookie_jsessionid: str) -> Tuple[bool, Optional[str]]:
    """开启 `dev_addr` 设备的 `dev_port` 端口充电，返回 (是否成功, 服务端消息)。"""
    url = "http://www.szlzxn.cn/wxn/beginCharge"

    payload = {
        "devaddress": dev_addr,
        "port": dev_port,
        "money": "7",
        "areaId": "6",
        "openId": "ouis3uOrvdmYNbSiOtUHD54vutjU",
        "beforemoney": "666",
        "devtypeid": "40",
        "fullStop": "0",
        "payType": "1",
        "safeOpen": "0",
        "safeCharge": "9",
        "edtType": "0",
        "efee": "110",
        "eCharge": "55",
        "serviceCharge": "55",
        "userId": "0",
        "yuan7": "0",
    }

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36"
        ),
        "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
        "Referer": "http://www.szlzxn.cn/wx/indexn.html",
    }

    cookies = {"JSESSIONID": cookie_jsessionid}

    try:
        response = requests.post(url, data=payload, headers=headers, cookies=cookies, timeout=30)
        response_json = response.json()
        return bool(response_json.get("success", False)), response_json.get("msg", None)
    except Exception as e:
        print(f"充电请求发送失败: {e}")
        return False, None


def _fallback_from_config(name: str, config: dict) -> Optional[str]:
    """命令行未提供时，可用环境变量或 src/config.json 兜底（不检查 target_date）。"""
    env_key = name.upper()
    if os.environ.get(env_key):
        return os.environ[env_key]
    return config.get(name, None)


def _load_config(path: str) -> dict:
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"读取配置文件 {path} 失败: {e}")
    return {}


def ParseArgs(argv: Optional[list] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="为指定设备的指定端口开启充电（启动即发送，不校验日期）",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--dev_addr", help="设备地址 devaddress，例如 8612345678901")
    parser.add_argument("--dev_port", help="设备端口号 port，例如 01")
    parser.add_argument("--cookie_jsessionid", help="登录后的 JSESSIONID Cookie 值")
    parser.add_argument("--max_attempt", type=int, default=20, help="最大尝试次数")
    parser.add_argument("--interval", type=int, default=60, help="两次尝试之间的间隔（秒）")
    parser.add_argument(
        "--config",
        default="src/config.json",
        help="命令行参数缺省时的兜底配置文件路径（允许含 dev_addr/dev_port/cookie_jsessionid）",
    )

    args = parser.parse_args(argv)

    # 缺省项用 环境变量 -> config.json 兜底
    config = _load_config(args.config)
    if not args.dev_addr:
        args.dev_addr = _fallback_from_config("dev_addr", config)
    if not args.dev_port:
        args.dev_port = _fallback_from_config("dev_port", config)
    if not args.cookie_jsessionid:
        args.cookie_jsessionid = _fallback_from_config("cookie_jsessionid", config)

    missing = [
        flag
        for flag, value in (
            ("--dev_addr", args.dev_addr),
            ("--dev_port", args.dev_port),
            ("--cookie_jsessionid", args.cookie_jsessionid),
        )
        if not value
    ]
    if missing:
        parser.error("缺少必要参数: " + ", ".join(missing))

    args.dev_addr = str(args.dev_addr)
    args.dev_port = str(args.dev_port)
    args.cookie_jsessionid = str(args.cookie_jsessionid)
    return args


def Main(argv: Optional[list] = None) -> int:
    args = ParseArgs(argv)

    print(f"[{GetCurrentTime(hours=8)} (GMT+8)] AutoNipudun(anpd) 脚本开始执行")
    print(f"准备为设备 {args.dev_addr} 的端口 {args.dev_port} 开启充电...")
    print(f"JSESSIONID: {args.cookie_jsessionid}")
    print("")

    for i in range(args.max_attempt):
        success, msg = BeginCharge(args.dev_addr, args.dev_port, args.cookie_jsessionid)
        if success:
            print(f"[{GetCurrentTime(hours=8)} (GMT+8) attempt {i + 1}] 充电开启成功")
            return 0
        print(f"[{GetCurrentTime(hours=8)} (GMT+8) attempt {i + 1}] 充电开启失败: {msg}")
        if i + 1 < args.max_attempt:
            time.sleep(args.interval)

    print(f"[{GetCurrentTime(hours=8)} (GMT+8)] 已达最大尝试次数 {args.max_attempt}，充电未开启")
    return 1


if __name__ == "__main__":
    sys.exit(Main())
