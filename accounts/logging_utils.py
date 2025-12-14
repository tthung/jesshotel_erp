from django.utils.timezone import now
from calendarapp.models import LocationIdentify
from accounts.network_info import get_router_info
from accounts.models import EventLog

def log_event(user, action, obj, request=None):
    # Lấy thông tin router
    router_info = get_router_info(request) if request else {}

    # Kiểm tra client_ip trong LocationIdentify
    location = None
    client_ip = router_info.get('client_ip')
    if client_ip:
        try:
            # Tìm Location dựa trên client_ip
            location = LocationIdentify.objects.get(client_ip=client_ip)
        except LocationIdentify.DoesNotExist:
            location = None  # Không tìm thấy Location

    # Tạo một EventLog
    log = EventLog.objects.create(
        user=user,
        full_name=user.get_full_name() if hasattr(user, 'get_full_name') else str(user),
        action_data=f"{action}: {str(obj)}",
        action=action,
        location=location,
        ssid=router_info.get('ssid'),
        bssid=router_info.get('bssid'),
        ip_address=router_info.get('ip_address'),
        client_ip= client_ip,
        default_gateway=router_info.get('gateway_ip'),
        datetime=now()
    )
    
    return log