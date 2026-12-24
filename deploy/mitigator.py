import ipaddress
import os
import subprocess
import threading
import time
from typing import Set


def _load_allowlist() -> Set[str]:
    raw = os.getenv(
        "ALLOWLIST_IPS",
        "127.0.0.1,172.28.0.1,172.28.0.10,172.28.0.21,172.28.0.22,172.28.0.23",
    )
    return {ip.strip() for ip in raw.split(",") if ip.strip()}


class IPBlockMitigator:
    def __init__(self, block_seconds: int = 300, dry_run: bool = False):
        self.block_seconds = block_seconds
        self.dry_run = dry_run
        self.allowlist = _load_allowlist()
        self._blocked_until: dict[str, float] = {}
        self._lock = threading.Lock()

    def _is_valid_ip(self, ip: str) -> bool:
        try:
            ipaddress.ip_address(ip)
            return True
        except ValueError:
            return False

    def _run_iptables(self, action: str, ip: str) -> bool:
        cmd = ["iptables", action, "INPUT", "-s", ip, "-j", "DROP"]
        if self.dry_run:
            print(f"[DRY-RUN] {' '.join(cmd)}")
            return True
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            return True
        except subprocess.CalledProcessError as exc:
            err = exc.stderr.decode(errors="ignore").strip()
            print(f"[MITIGATOR][WARN] iptables failed ({action} {ip}): {err}")
            return False

    def block_ip(self, ip: str, reason: str = "DDoS detected") -> bool:
        if not self._is_valid_ip(ip):
            return False
        if ip in self.allowlist:
            print(f"[MITIGATOR] Skip allowlisted IP: {ip}")
            return False

        now = time.time()
        with self._lock:
            if ip in self._blocked_until and self._blocked_until[ip] > now:
                return False
            self._blocked_until[ip] = now + self.block_seconds

        ok = self._run_iptables("-I", ip)
        if ok:
            print(f"[MITIGATOR] BLOCKED {ip} for {self.block_seconds}s ({reason})")
            timer = threading.Timer(self.block_seconds, self.unblock_ip, args=(ip,))
            timer.daemon = True
            timer.start()
        return ok

    def unblock_ip(self, ip: str) -> None:
        with self._lock:
            if ip not in self._blocked_until:
                return
            del self._blocked_until[ip]
        if self._run_iptables("-D", ip):
            print(f"[MITIGATOR] UNBLOCKED {ip}")

    def active_blocks(self) -> list[str]:
        now = time.time()
        with self._lock:
            return [ip for ip, exp in self._blocked_until.items() if exp > now]