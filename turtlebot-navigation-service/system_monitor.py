#!/usr/bin/env python3
import psutil
import csv
import time
import os
import pwd
from datetime import datetime

# Logging frequency
SYSTEM_LOG_INTERVAL = 1.0     # seconds
PROCESS_LOG_INTERVAL = 0.1     # seconds (10 Hz)

USER = "ubuntu"

# Resolve UID for filtering
try:
    TARGET_UID = pwd.getpwnam(USER).pw_uid
except KeyError:
    print(f"User {USER} not found")
    exit(1)

# Output files
SYSTEM_LOG = "system_stats.csv"
PROCESS_LOG = "process_stats.csv"

# High-resolution CPU tracking
last_cpu_times = {}   # pid -> (last_timestamp, last_total_cpu_seconds)

def init_csv():
    if not os.path.exists(SYSTEM_LOG):
        with open(SYSTEM_LOG, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "timestamp", "cpu_percent", "mem_percent",
                "read_bytes", "write_bytes",
                "net_recv", "net_sent", "cpu_temp"
            ])

    if not os.path.exists(PROCESS_LOG):
        with open(PROCESS_LOG, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "timestamp", "pid", "name",
                "cpu_percent_precise",  # NEW: high-resolution CPU
                "rss_memory", "cmdline"
            ])


# Read CPU temperature (Pi + Ubuntu compatible)
def get_cpu_temperature():
    paths = [
        "/sys/class/thermal/thermal_zone0/temp",
        "/sys/class/hwmon/hwmon0/temp1_input",
        "/sys/class/hwmon/hwmon1/temp1_input",
    ]
    for p in paths:
        if os.path.exists(p):
            try:
                return int(open(p).read().strip()) / 1000.0
            except:
                pass
    return None


def log_system_stats():
    timestamp = datetime.now().isoformat()

    cpu = psutil.cpu_percent()
    mem = psutil.virtual_memory().percent
    disk = psutil.disk_io_counters()
    net = psutil.net_io_counters()
    temp = get_cpu_temperature()

    with open(SYSTEM_LOG, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            timestamp, cpu, mem,
            disk.read_bytes, disk.write_bytes,
            net.bytes_recv, net.bytes_sent,
            temp
        ])


# ---------- High-Resolution CPU calculation ----------

def get_precise_cpu(p, timestamp_now):
    """
    Calculate CPU% using delta of cpu_times().
    CPU% = (Δproc_cpu / Δt) * (100 / cpu_count)
    """
    pid = p.pid

    try:
        t = p.cpu_times()
        total = t.user + t.system
    except Exception:
        return None

    if pid not in last_cpu_times:
        # First observation → store & return 0
        last_cpu_times[pid] = (timestamp_now, total)
        return 0.0

    last_t, last_total = last_cpu_times[pid]
    dt = timestamp_now - last_t
    d_cpu = total - last_total

    # Update stored values
    last_cpu_times[pid] = (timestamp_now, total)

    if dt <= 0:
        return 0.0

    return (d_cpu / dt) * 100.0 / psutil.cpu_count()


# ---------- Process filtering ----------

def matches_target_process(p):
    """Check user and process filters."""
    try:
        # user filter
        if not p.info["uids"] or p.info["uids"].real != TARGET_UID:
            return False

        name = (p.info["name"] or "").lower()
        cmd = " ".join(p.info["cmdline"]).lower() if p.info["cmdline"] else ""

        # match java
        if name == "java":
            return True

        # match python3 sensor_collector.py
        if "python3" in cmd and "sensor_collector.py" in cmd:
            return True

    except Exception:
        return False

    return False


# ---------- Process logging ----------

def log_process_stats():
    timestamp = datetime.now().isoformat()
    timestamp_now = time.time()

    with open(PROCESS_LOG, "a", newline="") as f:
        writer = csv.writer(f)

        for p in psutil.process_iter(["pid", "name", "uids",
                                      "cmdline", "memory_info"]):

            if not matches_target_process(p):
                continue

            try:
                cpu_precise = get_precise_cpu(p, timestamp_now)
                rss = p.info["memory_info"].rss
                cmd = " ".join(p.info["cmdline"]) if p.info["cmdline"] else ""

                writer.writerow([
                    timestamp, p.pid, p.info["name"],
                    f"{cpu_precise:.4f}", rss, cmd
                ])

            except (psutil.AccessDenied, psutil.NoSuchProcess):
                continue


# ---------- Main loop ----------

def main():
    print("")
    print("Running high-resolution monitoring…")
    print(f"User filter      : {USER}")
    print(f"Process filters  : 'python3 main.py' and 'java'")
    print(f"System interval  : {SYSTEM_LOG_INTERVAL}s")
    print(f"Process interval : {PROCESS_LOG_INTERVAL}s (10 Hz)")
    print("Output files     : system_stats.csv, process_stats.csv\n")

    init_csv()

    last_system_log = time.time()

    while True:
        now = time.time()

        # 1 Hz system logging
        if now - last_system_log >= SYSTEM_LOG_INTERVAL:
            log_system_stats()
            last_system_log = now

        # 10 Hz process logging
        log_process_stats()

        time.sleep(PROCESS_LOG_INTERVAL)


if __name__ == "__main__":
    main()
