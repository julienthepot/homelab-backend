#!/usr/bin/env python3
"""
System metrics collection service
Handles CPU, memory, disk, network, and process monitoring
"""

import psutil
import socket
import platform
import time
from datetime import datetime

# Store previous network stats for calculating speeds
prev_net_io = None
prev_time = time.time()


def get_system_metrics():
    """
    Collect comprehensive system metrics
    
    Returns:
        dict: System metrics with CPU, memory, disk, network, and process info
              Returns None if collection fails
    """
    global prev_net_io, prev_time
    
    try:
        # ==================== CPU Metrics ====================
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        cpu_freq = psutil.cpu_freq()
        
        # ==================== Memory Metrics ====================
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()
        
        # ==================== Disk Metrics ====================
        disk_partitions = []
        for partition in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disk_partitions.append({
                    'device': partition.device,
                    'mountpoint': partition.mountpoint,
                    'fstype': partition.fstype,
                    'total': usage.total,
                    'used': usage.used,
                    'free': usage.free,
                    'percent': usage.percent,
                    'total_gb': round(usage.total / (1024**3), 2),
                    'used_gb': round(usage.used / (1024**3), 2),
                    'free_gb': round(usage.free / (1024**3), 2)
                })
            except PermissionError:
                continue
        
        # ==================== Network Metrics ====================
        net_io = psutil.net_io_counters()
        current_time = time.time()
        time_delta = current_time - prev_time
        
        down_speed = 0
        up_speed = 0
        if prev_net_io:
            down_speed = max(0, (net_io.bytes_recv - prev_net_io.bytes_recv) / time_delta / (1024**2))
            up_speed = max(0, (net_io.bytes_sent - prev_net_io.bytes_sent) / time_delta / (1024**2))
        
        prev_net_io = net_io
        prev_time = current_time
        
        # ==================== Process Metrics ====================
        processes = []
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    processes.append({
                        'pid': proc.info['pid'],
                        'name': proc.info['name'][:30],
                        'cpu': proc.info['cpu_percent'] or 0,
                        'memory': proc.info['memory_percent'] or 0
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception:
            processes = []
        
        # ==================== System Info ====================
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime = int(time.time() - psutil.boot_time())
        
        # Temperature (if available)
        temperature = None
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                for name, entries in temps.items():
                    if entries:
                        temperature = entries[0].current
                        break
        except Exception:
            temperature = None
        
        # ==================== Build Response ====================
        metrics = {
            'timestamp': datetime.now().isoformat(),
            'cpu': {
                'percent': cpu_percent,
                'count': cpu_count,
                'freq_current': cpu_freq.current if cpu_freq else 0,
                'freq_max': cpu_freq.max if cpu_freq else 0
            },
            'memory': {
                'total': round(mem.total / (1024**3), 2),
                'used': round(mem.used / (1024**3), 2),
                'available': round(mem.available / (1024**3), 2),
                'percent': mem.percent,
                'cache': round(mem.cached / (1024**2) if hasattr(mem, 'cached') else 0),
                'swap_total': round(swap.total / (1024**3), 2),
                'swap_used': round(swap.used / (1024**3), 2)
            },
            'disk': {
                'partitions': disk_partitions
            },
            'network': {
                'down_speed': round(down_speed, 2),
                'up_speed': round(up_speed, 2),
                'bytes_recv': round(net_io.bytes_recv / (1024**3), 2),
                'bytes_sent': round(net_io.bytes_sent / (1024**3), 2),
                'packets_recv': net_io.packets_recv,
                'packets_sent': net_io.packets_sent
            },
            'system': {
                'hostname': socket.gethostname(),
                'platform': platform.system() + ' ' + platform.release(),
                'uptime': uptime,
                'boot_time': boot_time.isoformat(),
                'process_count': len(psutil.pids()),
                'temperature': temperature
            },
            'processes': sorted(processes, key=lambda x: x['cpu'] + x['memory'], reverse=True)[:10]
        }
        
        return metrics
        
    except Exception as e:
        print(f"[ERROR] Failed to collect metrics: {e}")
        return None
