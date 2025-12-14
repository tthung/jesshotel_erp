# task_master.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.contrib import messages
from django.http import HttpResponse
from django.conf import settings
from django.utils.timezone import now
from django.utils.text import slugify
from calendarapp.models import TaskMaster, TaskType, TaskArea, LocationPoint
from accounts.logging_utils import log_event
import segno
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
import os

@login_required
def task_master(request):
    task_masters = TaskMaster.objects.all()
    groups = Group.objects.all()
    task_areas = TaskArea.objects.all()
    task_types = TaskType.objects.all()
    location_points = LocationPoint.objects.all()

    return render(request, 'calendarapp/task_master.html', {
        'task_masters': task_masters,
        'groups': groups,
        'location_points': location_points,
        'parent': 'pages',
        'segment': 'task_master',
        'task_areas': task_areas,
        'task_types': task_types,
    })

@login_required
def add_task_master(request):
    if request.method == "POST":
        name = request.POST.get('name', '').strip()
        group_id = request.POST.get('default_group')
        location_point_id = request.POST.get('location_point')
        description = request.POST.get('description')
        active = request.POST.get('active', False) == 'on'  # Fix lỗi checkbox
        task_type_id = request.POST.get('task_type')
        area_id = request.POST.get('area')

        if not name:
            messages.error(request, 'Error: Task name is required!')
            return redirect('calendarapp:task_master')

        if not group_id:
            messages.error(request, 'Error: Group is required!')
            return redirect('calendarapp:task_master')

        try:
            group = Group.objects.get(id=group_id)
            task_type = TaskType.objects.get(id=task_type_id) if task_type_id else None
            area = TaskArea.objects.get(id=area_id) if area_id else None
            location_point = LocationPoint.objects.get(id=location_point_id) if location_point_id else None

            # Tạo TaskTemplate mới
            task_master = TaskMaster.objects.create(
                name=name,
                group=group,
                description=description,
                task_type=task_type,
                area=area,
                location_point=location_point,
                active=active,
                created_by=request.user,
                updated_by=request.user
            )

            # Ghi log sự kiện
            log_event(request.user, 'Add Task Master', task_master, request=request)
            messages.success(request, 'Task name added successfully!')

        except Group.DoesNotExist:
            messages.error(request, 'Error: Group not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

        return redirect('calendarapp:task_master')

    return redirect('calendarapp:task_master')

@login_required
def edit_task_master(request):
    if request.method == "POST":
        task_id = request.POST.get('task_id')
        name = request.POST.get('name')
        group_id = request.POST.get('default_group')
        location_point_id = request.POST.get('location_point')
        description = request.POST.get('description')
        active = request.POST.get('active', False) == 'on'
        task_type_id = request.POST.get('task_type')
        area_id = request.POST.get('area')

        try:
            task = TaskMaster.objects.get(id=task_id)
            group = Group.objects.get(id=group_id)
            task_type = TaskType.objects.get(id=task_type_id) if task_type_id else None
            area = TaskArea.objects.get(id=area_id) if area_id else None
            location_point = LocationPoint.objects.get(id=location_point_id) if location_point_id else None

            task.name = name
            task.group = group
            task.description = description
            task.active = active
            task.task_type = task_type
            task.area = area
            task.location_point = location_point
            task.updated_by = request.user
            task.save()

            log_event(request.user, 'Edit Task Template', task, request=request)
            messages.success(request, 'Task updated successfully!')

        except TaskMaster.DoesNotExist:
            messages.error(request, 'Error: Task not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

    return redirect('calendarapp:task_master')

@login_required
def generate_task_qr(request, task_id):
    task = get_object_or_404(TaskMaster, id=task_id)

    code = slugify(task.name.strip(), allow_unicode=False)   # "SPA Area" -> "spa-area"
    
    lp = task.location_point or (task.area.location_point if task.area else None)
    loc_slug = lp.slug if lp else "kp47"
    
    base_url = f"https://jesshotel.eu/erp/{loc_slug}/{code}"

    # --- cấu hình kích thước mục tiêu ---
    TARGET_CM = 5.0         # mục tiêu 5x5 cm
    PRINT_DPI = 300         # DPI in (nên 300 để in đẹp). Có thể hạ 96 nếu chỉ xem màn hình
    desired_px = int(TARGET_CM / 2.54 * PRINT_DPI)

    # --- tạo QR ---
    qr = segno.make(base_url, error='h')

    # border (quiet zone) nhỏ để tổng thể vừa 5cm
    border = 2

    # Tính scale tự động để tổng width gần bằng desired_px
    # Lấy kích thước khi scale=1 để suy ra số "module" + border
    base_w, _ = qr.symbol_size(scale=1, border=border)  # số pixel khi scale=1
    scale = max(1, desired_px // base_w)

    # Kích thước QR sau khi áp scale, dùng để vẽ ảnh nền
    qr_width, qr_height = qr.symbol_size(scale=scale, border=border)
    img = Image.new('RGB', (qr_width, qr_height), 'white')
    draw = ImageDraw.Draw(img)

    # Vùng logo (tùy chọn)
    logo_ratio = 0.25  # 25% chiều rộng QR
    logo_box_size = qr_width * logo_ratio
    logo_box = (
        qr_width / 2 - logo_box_size / 2,
        qr_height / 2 - logo_box_size / 2,
        qr_width / 2 + logo_box_size / 2,
        qr_height / 2 + logo_box_size / 2,
    )

    # Vẽ QR thủ công để chừa lỗ logo
    matrix = qr.matrix
    for r, row in enumerate(matrix):
        for c, val in enumerate(row):
            if not val:
                continue
            x = (c + border) * scale
            y = (r + border) * scale
            # Bỏ qua ô nằm trong vùng logo
            if (logo_box[0] <= x + scale and x <= logo_box[2] and
                logo_box[1] <= y + scale and y <= logo_box[3]):
                continue
            draw.rectangle((x, y, x + scale, y + scale), fill='black')

    # Dán logo nếu có
    logo_path = settings.STATIC_LOGO_PATH
    if os.path.exists(logo_path):
        logo = Image.open(logo_path).convert("RGBA")
        box_size = int(logo_box_size)
        logo = logo.resize((box_size, box_size), Image.Resampling.LANCZOS)
        # căn giữa chuẩn (không lệch +10 như trước)
        logo_pos = ((qr_width - box_size) // 2, (qr_height - box_size) // 2)
        img.paste(logo, logo_pos, logo)

    # --- Tiêu đề dưới QR ---
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    title_left = task.name
    title_right = task.task_type.name if task.task_type else ""
    title = f"{title_left} - {title_right}" if title_right else title_left

    # Cỡ chữ linh hoạt so với bề ngang QR
    # bắt đầu từ ~8% chiều rộng, giảm dần nếu tràn
    font_size = max(20, int(qr_width * 0.08))
    def measure(fs):
        f = ImageFont.truetype(font_path, size=fs)
        bbox = ImageDraw.Draw(Image.new("RGB", (1, 1))).textbbox((0, 0), title, font=f)
        return f, bbox[2] - bbox[0], bbox[3] - bbox[1]

    font, tw, th = measure(font_size)
    margin_w = int(qr_width * 0.08)
    while tw > (qr_width - margin_w) and font_size > 10:
        font_size -= 2
        font, tw, th = measure(font_size)

    spacing = max(20, int(qr_width * 0.04))
    bottom_margin = max(30, int(qr_width * 0.06))

    final_img = Image.new("RGB", (img.width, img.height + th + spacing + bottom_margin), "white")
    final_img.paste(img, (0, 0))
    draw_final = ImageDraw.Draw(final_img)
    text_y = img.height + spacing - (th // 2)
    draw_final.text(((img.width - tw) // 2, text_y), title, fill="black", font=font)

    # Lưu PNG, gắn DPI để in ra đúng ~5cm
    buffer = BytesIO()
    final_img.save(buffer, format="PNG", dpi=(PRINT_DPI, PRINT_DPI))
    buffer.seek(0)

    response = HttpResponse(buffer, content_type="image/png")
    safe_filename = f'{task.name.replace(" ", "_")}_qr.png'
    response['Content-Disposition'] = f'inline; filename="{safe_filename}"'
    return response