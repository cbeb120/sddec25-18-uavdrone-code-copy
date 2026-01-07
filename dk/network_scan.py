
import subprocess
import re
import platform
import socket
import ipaddress
import concurrent.futures
import threading
from typing import List, Set
import time

# To install nmap on Linux:
# sudo apt-get install nmap
# or
# snap install nmap

def get_local_network_interface():
    """
    Get the primary network interface and its IP address on Linux.
    """
    try:
        # Connect to a remote address to determine which interface is used
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
        return local_ip
    except Exception:
        return "192.168.1.1"  # fallback

def get_network_range():
    """
    Determine the network range (CIDR) for the current network.
    """
    try:
        local_ip = get_local_network_interface()
        
        # Get network info using ip route command
        result = subprocess.run(['ip', 'route'], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            lines = result.stdout.split('\n')
            for line in lines:
                if 'dev' in line and local_ip.split('.')[0:3] == line.split('/')[0].split('.')[0:3]:
                    if '/' in line:
                        network_part = line.split()[0]
                        if '/' in network_part:
                            return network_part
        
        # Fallback: assume /24 network
        network = '.'.join(local_ip.split('.')[:-1]) + '.0/24'
        return network
    except Exception:
        return "192.168.1.0/24"  # default fallback

def ping_host(ip: str) -> str:
    """
    Ping a single host to check if it's alive.
    Returns the IP if host is reachable, None otherwise.
    """
    try:
        # Use ping with timeout and single packet
        result = subprocess.run(
            ['ping', '-c', '1', '-W', '1', ip],
            capture_output=True,
            text=True,
            timeout=3
        )
        if result.returncode == 0:
            return ip
    except (subprocess.TimeoutExpired, subprocess.SubprocessError):
        pass
    return None

def scan_network_with_ping(network_range: str, max_workers: int = 50) -> List[str]:
    """
    Scan network using ping in parallel threads.
    """
    try:
        network = ipaddress.IPv4Network(network_range, strict=False)
        alive_hosts = []
        
        # Create list of IPs to scan
        ips_to_scan = [str(ip) for ip in network.hosts()]
        
        # Use ThreadPoolExecutor for parallel pinging
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_ip = {executor.submit(ping_host, ip): ip for ip in ips_to_scan}
            
            for future in concurrent.futures.as_completed(future_to_ip, timeout=30):
                result = future.result()
                if result:
                    alive_hosts.append(result)
    
    except Exception as e:
        print(f"Error in ping scan: {e}")
        alive_hosts = []
    
    return sorted(alive_hosts, key=lambda x: ipaddress.IPv4Address(x))

def scan_network_with_nmap(network_range: str) -> List[str]:
    """
    Scan network using nmap if available.
    """
    try:
        # Check if nmap is available
        subprocess.run(['which', 'nmap'], capture_output=True, check=True)
        
        # Run nmap host discovery scan
        result = subprocess.run(
            ['nmap', '-sn', network_range],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            # Extract IP addresses from nmap output
            ip_pattern = re.compile(r'Nmap scan report for (?:.*\s+)?\(?((?:\d{1,3}\.){3}\d{1,3})\)?')
            ips = ip_pattern.findall(result.stdout)
            return sorted(ips, key=lambda x: ipaddress.IPv4Address(x))
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        pass
    
    return []

def get_arp_table_ips() -> List[str]:
    """
    Get IP addresses from the ARP table.
    """
    try:
        # Try different ARP commands
        commands = [
            ['arp', '-a'],
            ['ip', 'neigh'],
            ['cat', '/proc/net/arp']
        ]
        
        for cmd in commands:
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    # Extract IP addresses
                    ip_pattern = re.compile(r'(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})')
                    ips = ip_pattern.findall(result.stdout)
                    if ips:
                        return list(set(ips))  # Remove duplicates
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
                continue
    except Exception:
        pass
    
    return []

def get_network_ips_linux() -> List[str]:
    """
    Comprehensive Linux network IP discovery using multiple methods.
    """
    all_ips = set()
    
    # Method 1: Check ARP table first (fastest)
    print("Checking ARP table...")
    arp_ips = get_arp_table_ips()
    all_ips.update(arp_ips)
    
    # Method 2: Try nmap if available
    try:
        network_range = get_network_range()
        print(f"Scanning network range: {network_range}")
        
        print("Trying nmap scan...")
        nmap_ips = scan_network_with_nmap(network_range)
        if nmap_ips:
            all_ips.update(nmap_ips)
            print(f"Nmap found {len(nmap_ips)} hosts")
        else:
            # Method 3: Fallback to ping scan
            print("Nmap not available or failed, using ping scan...")
            ping_ips = scan_network_with_ping(network_range)
            all_ips.update(ping_ips)
            print(f"Ping scan found {len(ping_ips)} hosts")
            
    except Exception as e:
        print(f"Error during network scan: {e}")
    
    # Filter and sort results
    filtered_ips = []
    for ip in all_ips:
        try:
            ip_obj = ipaddress.IPv4Address(ip)
            # Filter out localhost, broadcast, and network addresses
            if not ip_obj.is_loopback and not ip_obj.is_multicast and not ip_obj.is_reserved:
                if not ip.endswith('.0') and not ip.endswith('.255'):
                    filtered_ips.append(ip)
        except ipaddress.AddressValueError:
            pass
    
    return sorted(filtered_ips, key=lambda x: ipaddress.IPv4Address(x))

def get_network_ips():
    """
    Returns a list of IP addresses found on the local network.
    Works on both Windows and Linux with multiple discovery methods.
    """
    system = platform.system().lower()
    
    if system == 'windows':
        try:
            output = subprocess.check_output("arp -a", shell=True, timeout=15).decode()
            ip_pattern = re.compile(r"(\d+\.\d+\.\d+\.\d+)")
            ips = ip_pattern.findall(output)
            # Filter out broadcast and local addresses
            return [ip for ip in ips if not ip.endswith('.255') and not ip.endswith('.0') and ip != '127.0.0.1']
        except Exception as e:
            print(f"Error scanning network on Windows: {e}")
            return []
            
    elif system == 'linux':
        return get_network_ips_linux()
    else:
        raise NotImplementedError(f"Unsupported OS: {system}")

def get_network_info():
    """
    Get comprehensive network information including local IP and discovered hosts.
    """
    try:
        local_ip = get_local_network_interface()
        network_range = get_network_range()
        discovered_ips = get_network_ips()
        
        return {
            'local_ip': local_ip,
            'network_range': network_range,
            'discovered_hosts': discovered_ips,
            'total_hosts': len(discovered_ips)
        }
    except Exception as e:
        print(f"Error getting network info: {e}")
        return {
            'local_ip': 'unknown',
            'network_range': 'unknown',
            'discovered_hosts': [],
            'total_hosts': 0
        }
