from django.http import JsonResponse
import os
import re
import subprocess
import socket
import logging
import sys

logger = logging.getLogger(__name__)

def get_client_ip(request):
    # Lấy IP từ META
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        # Nếu có nhiều IP trong X-Forwarded-For, lấy IP đầu tiên
        client_ip = x_forwarded_for.split(',')[0]
    else:
        # Nếu không có X-Forwarded-For, sử dụng REMOTE_ADDR
        client_ip = request.META.get('REMOTE_ADDR', 'Unknown')
    return client_ip
    
def get_default_gateway():
    try:
        if os.name == 'nt':  # Windows
            result = subprocess.check_output("ipconfig", shell=True).decode()
            gateway = re.search(r"Default Gateway.*?: (\d+\.\d+\.\d+\.\d+)", result)
        elif sys.platform == "darwin":  # macOS
            result = subprocess.check_output("route -n get default", shell=True).decode()
            gateway = re.search(r"gateway: (\d+\.\d+\.\d+\.\d+)", result)
        else:  # Linux
            result = subprocess.check_output("ip route", shell=True).decode()
            gateway = re.search(r"default via (\d+\.\d+\.\d+\.\d+)", result)

        return gateway.group(1) if gateway else None
    except Exception as e:
        return f"Error: {e}"

def get_default_ip_localhost():
    try:
        # Cách 1: Lấy IP của localhost trực tiếp
        return socket.gethostbyname("localhost")
    except socket.gaierror:
        try:
            # Cách 2: Lấy IP bằng cách kết nối tới một host bất kỳ
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"  # Dùng IP mặc định nếu thất bại

def get_default_ip_server():
    # Lấy IP thực của server
    try:
        result = subprocess.check_output("hostname -I", shell=True).decode().strip()
        return result.split()[0]  # Lấy địa chỉ IP đầu tiên
    except Exception as e:
        return f"Error: {e}"

def get_router_mac(gateway_ip):
    try:
        result = subprocess.check_output(f"arp -a {gateway_ip}", shell=True).decode()
        mac_address = re.search(r"(([0-9A-Fa-f]{2}[-:]){5}[0-9A-Fa-f]{2})", result)
        return mac_address.group(0) if mac_address else "MAC address not found"
    except subprocess.CalledProcessError:
        return "Command failed or not found"
    except Exception as e:
        return str(e)

def get_ssid_and_bssid():
    if os.name == 'nt':  # Windows
        try:
            result = subprocess.check_output("netsh wlan show interfaces", shell=True).decode()
            logger.debug(f"Windows WiFi info: {result}")
            ssid = re.search(r"SSID\s*:\s*(.+)", result)
            bssid = re.search(r"BSSID\s*:\s*([0-9A-Fa-f:-]+)", result)
            return {
                "ssid": ssid.group(1).strip() if ssid else "ssid not found",
                "bssid": bssid.group(1).strip() if bssid else "bssid not found"
            }
        except Exception as e:
            logger.error(f"Error getting WiFi info on Windows: {e}")
            return {"ssid": "ssid not found", "bssid": "bssid not found"}
    else:  # macOS/Linux
        try:
            result = subprocess.check_output("nmcli -t -f ACTIVE,SSID,BSSID dev wifi", shell=True).decode()
            logger.debug(f"Linux WiFi info: {result}")
            active_network = [line.split(':') for line in result.splitlines() if "yes" in line]
            if active_network:
                ssid = active_network[0][1]
                bssid = active_network[0][2]
                return {"ssid": ssid, "bssid": bssid}
            return {"ssid": "ssid not found", "bssid": "bssid not found"}
        except Exception as e:
            logger.error(f"Error getting WiFi info on Linux/Mac: {e}")
            return {"ssid": "ssid not found", "bssid": "bssid not found"}

def get_router_info(request):
    """
    Lấy thông tin router và client IP từ request.
    """
    host = request.get_host()

    # Xác định môi trường (localhost hoặc server)
    if "127.0.0.1" in host or "localhost" in host:
        ip_address = get_default_ip_localhost()
    else:
        ip_address = get_default_ip_server()

    client_ip = get_client_ip(request)
    gateway_ip = get_default_gateway()
    mac_address = get_router_mac(gateway_ip) if gateway_ip else "No Gateway"
    wifi_info = get_ssid_and_bssid()

    return {
        "client_ip": client_ip,
        "ip_address": ip_address,
        "gateway_ip": gateway_ip,
        "router_mac": mac_address,
        "ssid": wifi_info.get("ssid"),
        "bssid": wifi_info.get("bssid"),
        "note": "Server is not connected to WiFi" if wifi_info.get("ssid") == "ssid not found" else ""
    }

def router_info_view(request):
    try:
        router_info = get_router_info(request)
        return JsonResponse(router_info)
    except Exception as e:
        logger.exception("Error getting router info")
        return JsonResponse({"error": str(e)}, status=200)