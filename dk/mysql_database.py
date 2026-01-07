# pip install mysql-connector-python
import time
from platform import node
import mysql.connector
from typing import List, Tuple

from network_scan import get_network_ips

server_ip = None
return_dummy_once = False
# HOME: (42.032586, -93.703556)
dummy_data: List[Tuple[float, float]] = [
    (42.032345, -93.703433),       # WP1
    (42.032712, -93.703271)         # WP2
]
start_check_time = 5
ip_check_limit = 5
ip_check_timeout = 1

start_check_fail_counter = 0

def query(query, ip=None):
    global server_ip
    if ip is None:
        ip = server_ip
    try:
        conn = mysql.connector.connect(
            host=ip,
            user='seniorDesign',
            password='password',
            database='senior_design',
            connection_timeout=ip_check_timeout
        )
        cursor = conn.cursor()
        cursor.execute(query)
        # Check if query is SELECT
        if query.strip().lower().startswith('select'):
            result = cursor.fetchall()
            cursor.close()
            conn.close()
            return result
        else:
            conn.commit()
            cursor.close()
            conn.close()
            return None
    except mysql.connector.Error as e:
        print(f"Failed to connect to {ip}")
        return None
    
def get_dummy_data():
    return dummy_data

def wait_for_start():
    # Will wait for a start signal from the webapp, then will return the nodes. If no server is found it will return None.
    global return_dummy_once
    
    find_server_ip()
    if(server_ip is None):
        print("No server found so returning None")
        return None
    else:
        while not check_for_start():
            print("Waiting for remote start...")
            time.sleep(start_check_time)
        return fetch_nodes()

def find_server_ip():
    global server_ip
    if(server_ip is not None):
        return
    ips = get_network_ips()
    print(f"Discovered IPs: {ips}")
    # if len(ips) > ip_check_limit:
    #     print(f"Too many IPs found,{ips}")
    #     return
    for ip in reversed(ips):
        if(try_connection(ip)):
            server_ip = ip
            notify_connected_query()
            set_start_false_query()
            break

def try_connection(ip):
    print(f"Trying MySQL connection at {ip}...")
    result = try_connection_query(ip)
    if(result is None):
        print(f"Failed")
        return False
    print(f"Success")
    return True

def check_for_start():
    global start_check_fail_counter
    result = check_for_start_query()
    if result is None:
        handle_connection_failure()
        return False
    result = list(result[0])[1] == 1
    start_check_fail_counter = 0
    if(result):
        set_start_false_query()
    return result

def set_start_false_query():
    query("Update remote_start SET start = '0' WHERE Id = '0'")

def check_for_start_query():
    result = query("SELECT * FROM remote_start WHERE Id = '0'")
    return result

def try_connection_query(ip):
    result = query("SELECT * FROM remote_start", ip=ip)
    return result

def notify_connected_query():
    query("UPDATE remote_start SET start = start + 1 WHERE Id = '1'")

def fetch_nodes():
    query_result = query("SELECT * FROM nodes")
    if query_result is not None:
        return cast_nodes(query_result)
    print("Could not connect to MySQL server on any discovered IP address")
    return None

def handle_connection_failure():
    global start_check_fail_counter
    print("Error checking for remote start")
    start_check_fail_counter += 1
    if start_check_fail_counter >= 3:
        print("Multiple errors checking for remote start, resetting server_ip")
        reset_server()

def reset_server():
    global server_ip
    server_ip = None
    find_server_ip()

def cast_nodes(nodes) -> List[Tuple[float, float]]:
    processed_nodes: List[Tuple[float, float]] = []
    for row in nodes:
        try:
            # Extract latitude and longitude (assuming they are in positions 2 and 3)
            lat = float(row[2]) if len(row) > 2 else 0.0
            lng = float(row[3]) if len(row) > 3 else 0.0
            processed_nodes.append((lat, lng))
        except (ValueError, IndexError) as e:
            print(f"Error processing node row {row}: {e}")
            # Skip invalid rows or use default coordinates
            continue
    return processed_nodes