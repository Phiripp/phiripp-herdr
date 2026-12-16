#!/usr/bin/env python3
"""One reading of this Mac for Herdr's machine-stats-top sidebar mod, printed as JSON.

CPU, memory (as Activity Monitor counts it), swap, GPU, system disk, battery, and the
processes using the most CPU and the most memory. Reads only; takes about a second because
top needs two samples to measure CPU.
"""
import ctypes
import ctypes.util
import json
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor


def run(*argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return ""


def core_ticks():
    """(busy, total) clock ticks of each core since boot, from the kernel's per-processor counters."""
    try:
        lib = ctypes.CDLL(ctypes.util.find_library("c"))
        lib.mach_host_self.restype = ctypes.c_uint
        count, info, length = ctypes.c_uint(), ctypes.POINTER(ctypes.c_int)(), ctypes.c_uint()
        # PROCESSOR_CPU_LOAD_INFO = 2: four counters per core (user, system, idle, nice).
        if lib.host_processor_info(lib.mach_host_self(), 2, ctypes.byref(count), ctypes.byref(info), ctypes.byref(length)) != 0:
            return []
        out = []
        for i in range(count.value):
            user, system, idle, nice = (info[4 * i + k] & 0xFFFFFFFF for k in range(4))
            out.append((user + system + nice, user + system + nice + idle))
        lib.vm_deallocate(lib.mach_task_self(), ctypes.c_void_p(ctypes.addressof(info.contents)), ctypes.c_size_t(length.value * 4))
        return out
    except Exception:
        return []


def size(text):
    """top's 352M+, 4928K-, 2G -> bytes."""
    m = re.match(r"([\d.]+)([BKMGT]?)", text)
    if not m:
        return 0
    return int(float(m.group(1)) * {"": 1, "B": 1, "K": 1 << 10, "M": 1 << 20, "G": 1 << 30, "T": 1 << 40}[m.group(2)])


def rows(text):
    """Process rows of the last sample: pid, cpu, mem, command."""
    last = text[text.rfind("\nPID "):]
    out = []
    for line in last.splitlines()[1:]:
        parts = line.split(None, 3)
        if len(parts) == 4 and parts[0].isdigit():
            out.append({"pid": int(parts[0]), "cpu": float(parts[1]), "mem": size(parts[2]), "name": parts[3].strip()})
    return out


def names(processes):
    """top cuts names at 16 characters and shows Claude Code as its version number."""
    pids = ",".join(str(p["pid"]) for p in processes)
    if not pids:
        return
    paths = {}
    for line in run("ps", "-o", "pid=,comm=", "-p", pids).splitlines():
        pid, _, path = line.strip().partition(" ")
        if pid.isdigit():
            paths[int(pid)] = path.strip()
    for p in processes:
        path = paths.get(p["pid"])
        if not path:
            continue
        base = path.rsplit("/", 1)[-1]
        if re.fullmatch(r"[\d.]+", base) and "claude" in path.lower():
            base = "claude"
        app = re.search(r"/([^/]+)\.app/", path)
        p["name"] = base
        if app and app.group(1) != base:
            p["app"] = app.group(1)


def main():
    before, started = core_ticks(), time.time()
    with ThreadPoolExecutor(8) as pool:
        jobs = {
            "cpu": pool.submit(run, "top", "-l", "2", "-s", "1", "-n", "6", "-o", "cpu", "-stats", "pid,cpu,mem,command"),
            "mem": pool.submit(run, "top", "-l", "1", "-n", "6", "-o", "mem", "-stats", "pid,cpu,mem,command"),
            "vm": pool.submit(run, "vm_stat"),
            "sys": pool.submit(run, "sysctl", "-n", "hw.memsize", "hw.ncpu", "vm.swapusage", "machdep.cpu.brand_string"),
            "gpu": pool.submit(run, "ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"),
            "disk": pool.submit(run, "df", "-k", "/System/Volumes/Data"),
            "batt": pool.submit(run, "pmset", "-g", "batt"),
        }
        got = {k: j.result() for k, j in jobs.items()}
    time.sleep(max(0.0, 0.5 - (time.time() - started)))
    after = core_ticks()

    sys_lines = got["sys"].splitlines() + ["", "", "", ""]
    total = int(sys_lines[0] or 0)
    cores = int(sys_lines[1] or 1)
    out = {"chip": sys_lines[3].strip(), "cores": cores}

    if before and len(before) == len(after):
        out["per_core"] = [round(100 * (b2 - b1) / (t2 - t1), 1) if t2 > t1 else 0.0
                           for (b1, t1), (b2, t2) in zip(before, after)]
    usage = re.findall(r"CPU usage: ([\d.]+)% user, ([\d.]+)% sys", got["cpu"])
    if usage:
        user, system = map(float, usage[-1])
        out["cpu"] = {"pct": user + system, "user": user, "sys": system}
    load = re.findall(r"Load Avg: ([\d.]+)", got["cpu"])
    if load:
        out["load"] = float(load[-1])

    page = int((re.search(r"page size of (\d+)", got["vm"]) or [0, 16384])[1])
    pages = {k.strip('"'): int(v) for k, v in re.findall(r'^"?([^:\n]+?)"?:\s+(\d+)\.', got["vm"], re.M)}
    if total and pages:
        app = (pages.get("Anonymous pages", 0) - pages.get("Pages purgeable", 0)) * page
        wired = pages.get("Pages wired down", 0) * page
        compressed = pages.get("Pages occupied by compressor", 0) * page
        used = app + wired + compressed
        out["mem"] = {"pct": 100 * used / total, "used": used, "total": total, "app": app, "wired": wired, "compressed": compressed}
    swap = re.search(r"total = ([\d.]+[KMGT])\s+used = ([\d.]+[KMGT])", sys_lines[2])
    if swap:
        out["swap"] = {"used": size(swap.group(2)), "total": size(swap.group(1))}

    gpu = re.search(r'"Device Utilization %"=(\d+)', got["gpu"])
    if gpu:
        out["gpu"] = {"pct": int(gpu.group(1))}
        mem = re.search(r'"In use system memory"=(\d+)', got["gpu"])
        if mem:
            out["gpu"]["mem"] = int(mem.group(1))

    disk = got["disk"].splitlines()[-1].split() if got["disk"].strip() else []
    if len(disk) > 3 and disk[1].isdigit():
        size_b, free = int(disk[1]) * 1024, int(disk[3]) * 1024
        out["disk"] = {"pct": 100 * (size_b - free) / size_b, "used": size_b - free, "total": size_b}

    batt = re.search(r"(\d+)%;\s*([^;]+);", got["batt"])
    if batt:
        out["battery"] = {"pct": int(batt.group(1)), "state": batt.group(2).strip()}

    by_cpu = [p for p in rows(got["cpu"]) if p["name"] != "top"][:5]
    by_mem = rows(got["mem"])[:5]
    names(by_cpu + by_mem)
    out["top_cpu"], out["top_mem"] = by_cpu, by_mem
    print(json.dumps(out))


main()
