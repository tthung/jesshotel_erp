from ssoegw.models import Employee
from checktime.models import CheckTime
from django.db.models import Max, Q
from django.utils import timezone
from datetime import timedelta, datetime


def employee_context(request):
    if request.user.is_authenticated:
        try:
            # Lấy đối tượng Employee cho người dùng hiện tại
            employee = request.user.employee
            # Lấy danh sách các nhóm của nhân viên
            employee_groups = employee.groups.all()
            # Thêm thông tin các nhóm vào context nếu cần
            return {'employee': employee, 'employee_groups': employee_groups}
        except Employee.DoesNotExist:
            # Nếu không có Employee liên kết với User, trả về None
            employee = None
            return {'employee': employee}
    else:
        # Nếu người dùng chưa đăng nhập, trả về None cho employee
        return {'employee': None}


def permissions_context(request):
    if request.user.is_authenticated:
        # Lấy danh sách tên Group từ Employee
        user_groups = (
            request.user.employee.groups.values_list('name', flat=True)
            if hasattr(request.user, 'employee') else []
        )

        # Lấy danh sách Roles từ Employee
        user_roles = (
            request.user.employee.roles.values_list('name', flat=True)
            if hasattr(request.user, 'employee') else []
        )

        return {
            'is_admin': request.user.is_superuser,  # SuperUser
            'is_manager': request.user.is_manager,  # Manager
            'is_staff': request.user.is_staff,      # User bình thường
            'user_groups': list(user_groups),       # Danh sách Group
            'user_roles': list(user_roles),         # Danh sách Role
        }

    # Trường hợp không xác thực
    return {
        'is_admin': False,
        'is_manager': False,
        'is_staff': False,
        'user_groups': [],
        'user_roles': [],
    }



def active_users_count(request):
    today = timezone.localdate()  # Lấy ngày hiện tại với múi giờ chính xác

    # Tính thời gian bắt đầu và kết thúc của ngày hôm nay
    start_of_day = timezone.make_aware(datetime.combine(today, datetime.min.time()))  # Bắt đầu ngày
    end_of_day = start_of_day + timedelta(days=1)  # Kết thúc ngày hôm nay (00:00 của ngày tiếp theo)

    # Lấy tất cả các user đã "checkin" trong ngày
    checkins = CheckTime.objects.filter(
        is_check="checkin",  # Chỉ lấy các bản ghi 'checkin'
        active=True,  # Chỉ lấy các bản ghi đang hoạt động
        datetime__gte=start_of_day,  # Lọc từ đầu ngày
        datetime__lt=end_of_day  # Lọc đến trước cuối ngày
    ).values("user_id")  # Lấy danh sách user_id

    # Lấy danh sách user đã "checkout" trong ngày
    checkouts = CheckTime.objects.filter(
        is_check="checkout",  # Chỉ lấy các bản ghi 'checkout'
        active=True,  # Chỉ lấy các bản ghi đang hoạt động
        datetime__gte=start_of_day,  # Lọc từ đầu ngày
        datetime__lt=end_of_day  # Lọc đến trước cuối ngày
    ).values("user_id")  # Lấy danh sách user_id

    # Loại bỏ các user đã checkout khỏi danh sách checkin
    active_user_ids = set(user["user_id"] for user in checkins) - set(user["user_id"] for user in checkouts)

    # Số lượng user đang hoạt động
    active_users = len(active_user_ids)

    return {"active_users_count": active_users}