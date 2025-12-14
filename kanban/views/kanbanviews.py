# kanban/views.py
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.http import JsonResponse, HttpResponseBadRequest, Http404
from django.db import transaction
from django.db.models import Max, F
from django.conf import settings
from django.utils import timezone
from django.utils.timezone import localtime
from datetime import datetime
import datetime as dt
from kanban.models import KanbanBoard, KanbanColumn, KanbanCard, KanbanAttachment
from accounts.models import User
import os

# ---------- Helpers ----------
def _parse_month(s: str):
    try:
        dt = datetime.strptime(s, "%Y-%m")
        return dt.year, dt.month
    except Exception:
        return None, None

def _month_range_utc(year: int, month: int):
    tz = timezone.get_current_timezone()  # zoneinfo tz
    start_local = datetime(year, month, 1, 0, 0, 0, tzinfo=tz)
    if month == 12:
        next_local = datetime(year + 1, 1, 1, 0, 0, 0, tzinfo=tz)
    else:
        next_local = datetime(year, month + 1, 1, 0, 0, 0, tzinfo=tz)

    return start_local.astimezone(dt.timezone.utc), next_local.astimezone(dt.timezone.utc)


def _filtered_count(col: KanbanColumn, year=None, month=None):
    qs = KanbanCard.objects.filter(column=col)
    if col.slug == "done" and year and month:
        start_utc, end_utc = _month_range_utc(year, month)
        qs = qs.filter(done_at__gte=start_utc, done_at__lt=end_utc)
    return qs.count()

# ---------- Views ----------
@login_required
def board_default(request):
    default_slug = getattr(settings, 'KANBAN_DEFAULT_SLUG', 'tasks')
    slug = KanbanBoard.objects.filter(slug=default_slug).values_list('slug', flat=True).first()
    if not slug:
        slug = KanbanBoard.objects.order_by('id').values_list('slug', flat=True).first()
    if not slug:
        raise Http404("No Kanban boards exist")
    return redirect('kanban:board', slug=slug)

@login_required
def board_view(request, slug):
    board = get_object_or_404(KanbanBoard, slug=slug)

    ym = (request.GET.get("month") or "").strip()
    year = month = None
    if ym:
        year, month = _parse_month(ym)

    # fallback: tháng hiện tại (local)
    if not year or not month:
        today = timezone.localdate()
        year, month = today.year, today.month
        ym = f"{year:04d}-{month:02d}"

    now_ym = timezone.localdate().strftime("%Y-%m")  # để JS so sánh với "tháng hiện tại" theo local

    columns = list(board.board_columns.all().order_by("position"))

    # lấy cards theo filter tháng cho cột done bằng khoảng UTC, các cột khác hiển thị full
    for col in columns:
        qs = col.column_kanban_cards.order_by("position")
        if col.slug == "done":
            start_utc, end_utc = _month_range_utc(year, month)
            qs = qs.filter(done_at__gte=start_utc, done_at__lt=end_utc)
        col.cards_filtered = list(qs)
        col.count_filtered = len(col.cards_filtered)

    if request.user.is_superuser:
        users = User.objects.all()
    else:
        users = User.objects.filter(groups__in=request.user.groups.all())

    return render(
        request,
        "kanban/board.html",
        {
            "board": board,
            "columns": columns,
            "filter_ym": ym,
            "now_ym": now_ym,           # <— thêm biến này cho JS
            "parent": "pages",
            "segment": "kanban",
            "users": users,
        },
    )

@require_POST
@transaction.atomic
@login_required
def column_create(request):
    board_id = request.POST.get("board_id")
    name = (request.POST.get("name") or "").strip()
    if not (board_id and name):
        return HttpResponseBadRequest("Missing fields")
    board = get_object_or_404(KanbanBoard, id=board_id)
    pos = (board.board_columns.aggregate(mx=Max("position"))["mx"] or 0) + 1
    col = KanbanColumn.objects.create(
        board=board, name=name, slug=name.lower().replace(" ","-"),
        position=pos, color="bg-slate-50"
    )
    return JsonResponse({"ok": True, "column_id": col.id, "position": col.position})

@require_POST
@transaction.atomic
@login_required
def column_reorder(request):
    ids = request.POST.getlist("column_ids[]")
    for idx, cid in enumerate(ids):
        KanbanColumn.objects.filter(id=cid).update(position=idx)
    return JsonResponse({"ok": True})

@login_required
def card_detail(request, card_id):
    card = get_object_or_404(KanbanCard, id=card_id)

    def _is_image(path):
        ext = os.path.splitext(path)[1].lower()
        return ext in [".jpg",".jpeg",".png",".gif",".webp",".bmp",".svg",".avif",".heic"]

    atts = []
    for a in card.kanban_attachments.all().order_by("-uploaded_at"):
        atts.append({
            "id": a.id,
            "url": a.file.url,
            "name": os.path.basename(a.file.name),
            "is_image": _is_image(a.file.name),
            "uploaded_at": localtime(a.uploaded_at).isoformat(),
        })

    return JsonResponse({
        "ok": True,
        "card": {
            "id": card.id,
            "title": card.title,
            "description": card.description,
            "date_assign": card.date_assign.isoformat() if card.date_assign else "",
            "due_date": card.due_date.isoformat() if card.due_date else "",
            "assignee_id": card.assignee_id,
        },
        "attachments": atts,
    })

@require_POST
@login_required
def card_create(request):
    title = (request.POST.get("title") or "").strip()
    column_id = request.POST.get("column_id")
    board_id = request.POST.get("board_id")
    assignee_id = (request.POST.get("assignee_id") or "").strip()
    date_assign = (request.POST.get("date_assign") or "").strip()

    if not (title and column_id and board_id):
        return HttpResponseBadRequest("Missing fields")

    board = get_object_or_404(KanbanBoard, id=board_id)
    col = get_object_or_404(KanbanColumn, id=column_id, board=board)

    assignee_obj = get_object_or_404(User, id=assignee_id) if assignee_id else request.user
    next_pos = (col.column_kanban_cards.aggregate(mx=Max("position"))["mx"] or 0) + 1

    card = KanbanCard.objects.create(
        board=board,
        column=col,
        title=title,
        position=next_pos,
        assignee=assignee_obj,
        date_assign=(date_assign or None),
        created_by=request.user,
        updated_by=request.user,
        # Nếu tạo trực tiếp vào cột DONE thì set luôn done_at (tránh reload bị "mất" do filter theo tháng)
        done_at=timezone.now() if col.slug == "done" else None,
    )

    assignee_display = card.assignee.name if card.assignee and getattr(card.assignee, "name", None) else (card.assignee.username if card.assignee else "")

    return JsonResponse({
        "ok": True,
        "card_id": card.id,
        "title": card.title,
        "position": card.position,
        "assignee_display": assignee_display,
        "date_assign": str(card.date_assign) if card.date_assign else "",
        "column_id": col.id,
        "column_count": col.column_kanban_cards.count(),
    })

@require_POST
@transaction.atomic
@login_required
def card_move(request):
    try:
        card_id = int(request.POST.get("card_id"))
        to_column_id = int(request.POST.get("to_column_id"))
        new_pos = int(request.POST.get("new_position"))
    except (TypeError, ValueError):
        return HttpResponseBadRequest("Invalid payload")

    card = get_object_or_404(KanbanCard, id=card_id)
    from_col = card.column
    to_col = get_object_or_404(KanbanColumn, id=to_column_id, board=card.board)

    # dồn vị trí
    KanbanCard.objects.filter(column=to_col, position__gte=new_pos).update(position=F("position")+1)
    KanbanCard.objects.filter(column=from_col, position__gt=card.position).update(position=F("position")-1)

    # move
    card.column = to_col
    card.position = new_pos
    card.updated_by = request.user

    # cập nhật done_at đúng logic
    if to_col.slug == "done" and from_col.slug != "done":
        card.done_at = timezone.now()
    elif from_col.slug == "done" and to_col.slug != "done":
        card.done_at = None
    # nếu từ done sang done thì giữ nguyên

    card.save(update_fields=["column", "position", "updated_by", "done_at"])

    year = month = None
    ym = (request.POST.get("month") or "").strip()
    if ym:
        year, month = _parse_month(ym)

    return JsonResponse({
        "ok": True,
        "from_column_id": from_col.id,
        "to_column_id": to_col.id,
        "from_count": from_col.column_kanban_cards.count(),
        "to_count": to_col.column_kanban_cards.count(),
        "from_count_filt": _filtered_count(from_col, year, month),
        "to_count_filt": _filtered_count(to_col, year, month),
    })

@require_POST
@login_required
def card_update(request, card_id):
    card = get_object_or_404(KanbanCard, id=card_id)
    card.title = request.POST.get("title", card.title)
    card.description = request.POST.get("description", card.description)
    card.date_assign = request.POST.get("date_assign") or None
    card.due_date = request.POST.get("due_date") or None
    card.assignee_id = request.POST.get("assignee_id") or None
    card.updated_by = request.user
    card.updated_at = timezone.now()
    card.save()

    for f in request.FILES.getlist("attachments"):
        KanbanAttachment.objects.create(card=card, file=f)

    return JsonResponse({"ok": True})

@require_POST
@login_required
def card_delete(request, card_id):
    card = get_object_or_404(KanbanCard, id=card_id)
    col = card.column
    card.delete()

    year = month = None
    ym = (request.POST.get("month") or "").strip()
    if ym:
        year, month = _parse_month(ym)

    return JsonResponse({
        "ok": True,
        "column_id": col.id,
        "column_count": KanbanCard.objects.filter(column=col).count(),
        "column_count_filt": _filtered_count(col, year, month),
    })