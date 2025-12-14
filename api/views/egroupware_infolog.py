from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.http.response import HttpResponseBase
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
import json
import requests
from calendarapp.models import TaskTemplate 
from accounts.models import ExtendedGroup
from datetime import datetime, timezone
import time

@csrf_exempt
@login_required
def task_list(request):
    return render(request, "api/egroupware/tasks.html", {
        'parent': 'pages',
        'segment': 'tasks',
    })

def fetch_tasks(request):
    API_URL = settings.EGROUPWARE_API_URL
    username = request.user.username
    password = settings.EGROUPWARE_CREDENTIALS.get('password')

    # Lấy status từ query params
    status_filter = request.GET.get("status", "").strip()

    api_url = f"{API_URL}/{username}/infolog/"
    headers = {"Accept": "application/pretty+json"}

    response = requests.get(api_url, auth=(username, password), headers=headers)
    if response.status_code != 200:
        return JsonResponse({"error": f"Failed to fetch tasks: {response.status_code}"}, status=500)

    data = response.json().get("responses", {})

    tasks = {}
    sub_task_mapping = {}

    for task_url, task in data.items():
        task_id = task_url.split("/")[-1]
        title = task.get("title", "Unknown")
        progress = task.get("progress", "unknown")  # Trạng thái của task
        percent_complete = task.get("percentComplete", 0)
        created = task.get("created", "2000-01-01T00:00:00")

        parent_id = None
        if "relatedTo" in task:
            for parent_uid, relation in task["relatedTo"].items():
                if relation["relation"] == "parent":
                    parent_id = parent_uid.split("-")[1]

        # Lọc theo status nếu có
        if status_filter and progress != status_filter:
            continue  # Bỏ qua task không khớp với filter

        if parent_id:
            if parent_id not in sub_task_mapping:
                sub_task_mapping[parent_id] = []
            sub_task_mapping[parent_id].append({
                "id": task_id,
                "title": title,
                "progress": progress,
                "percentComplete": percent_complete
            })
        else:
            tasks[task_id] = {
                "title": title,
                "progress": progress,
                "percentComplete": percent_complete,
                "sub_tasks": [],
                "created": created  # Thêm created để sắp xếp
            }

    # Gán sub-task vào task cha
    for parent_id, sub_tasks in sub_task_mapping.items():
        if parent_id in tasks:
            tasks[parent_id]["sub_tasks"] = sub_tasks

    # Sắp xếp theo ngày tạo mới nhất và ID giảm dần
    sorted_tasks = dict(sorted(tasks.items(), key=lambda x: (x[1]["created"], int(x[0])), reverse=True))

    return JsonResponse(sorted_tasks, safe=False)

def fetch_subtasks(request, task_id):
    API_URL = settings.EGROUPWARE_API_URL
    username = request.user.username
    password = settings.EGROUPWARE_CREDENTIALS.get('password')

    api_url = f"{API_URL}/{username}/infolog/"
    headers = {"Accept": "application/pretty+json"}

    response = requests.get(api_url, auth=(username, password), headers=headers)
    if response.status_code != 200:
        return JsonResponse({"error": "Failed to fetch tasks"}, status=500)

    data = response.json().get("responses", {})

    print(f"🔹 Fetching subtasks for Task ID: {task_id}")
    print(f"🔍 Available task keys in API response: {list(data.keys())}")  # Debug danh sách task

    sub_tasks = []
    parent_title = "Unknown Task"

    # 🔹 Tìm task cha chính xác
    parent_key = None
    for key in data.keys():
        if key.endswith(f"/infolog/{task_id}"):
            parent_key = key
            break  # ✅ Dừng ngay khi tìm thấy

    if parent_key:
        parent_title = data[parent_key].get("title", "Unknown Task")
        print(f"✅ Parent Task found: {parent_title}")
    else:
        print(f"❌ Task {task_id} not found in API response!")

    # 🔹 Tìm sub-tasks có `relatedTo` khớp `infolog-{task_id}`
    for task_url, task in data.items():
        task_id_from_url = task_url.split("/")[-1]
        related_tasks = task.get("relatedTo", {})

        print(f"🔍 Task {task_id_from_url} has relatedTo: {json.dumps(related_tasks, indent=2)}")

        for related_task_id, relation in related_tasks.items():
            if relation.get("relation") == "parent":
                parent_id = related_task_id.split("-")[1]  # Lấy đúng ID cha từ relatedTo
                if parent_id == str(task_id):  # ✅ So sánh với task cha
                    sub_tasks.append({
                        "id": task_id_from_url,
                        "title": task.get("title", "Unknown"),
                        "progress": task.get("progress", "unknown"),
                        "percentComplete": task.get("percentComplete", 0),
                    })
                    print(f"✅ Sub-task found: {task.get('title', 'Unknown')} under Parent {parent_id}")

    return JsonResponse({"parent_title": parent_title, "sub_tasks": sub_tasks})

@csrf_exempt
def add_task(request):
    if request.method == "POST":
        try:
            username = request.user.username
            password = settings.EGROUPWARE_CREDENTIALS.get('password')

            api_url = f"{settings.EGROUPWARE_API_URL}/{username}/infolog/"
            data = json.loads(request.body)

            # Lấy danh sách participants từ request
            participants = data.get("participants", [])

            # Thêm người tạo task vào danh sách participants
            participants.append({
                "name": username,
                "email": request.user.email,
                "roles": { "owner": True }
            })

            payload = {
                "title": data.get("title"),
                "start": data.get("start"),
                "timeZone": "Asia/Ho_Chi_Minh",
                "duration": data.get("duration", ""),
                "due": data.get("due", ""),
                "description": data.get("description", ""),
                "priority": data.get("priority", 9),
                "participants": participants
            }

            # Nếu có nhiệm vụ cha, thêm `relatedTo`
            if "relatedTo" in data:
                payload["relatedTo"] = data["relatedTo"]

            headers = {
                "Content-Type": "application/json",
                "Prefer": "return=representation",
                "Accept": "application/pretty+json"
            }

            response = requests.post(api_url, auth=(username, password), headers=headers, json=payload)

            if response.status_code in [200, 201]:
                return JsonResponse(response.json(), status=response.status_code)
            else:
                return JsonResponse({
                    "error": "Failed to create task",
                    "status_code": response.status_code,
                    "response_text": response.text
                }, status=response.status_code)

        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON format"}, status=400)

@csrf_exempt
def batch_update_tasks(request) -> HttpResponseBase:    
    """ Cập nhật trạng thái nhiều task/sub-task cùng lúc, và cập nhật task cha """
    if request.method == "PATCH":
        try:
            raw_body = request.body.decode("utf-8").strip()
            print(f"🔹 Raw request body: {raw_body}")

            if not raw_body:
                print("❌ [ERROR] Empty request body!")
                return JsonResponse({"error": "Empty request body"}, status=400)

            try:
                data = json.loads(raw_body)
                print(f"✅ JSON Parsed: {data}")
            except json.JSONDecodeError as e:
                print(f"❌ [ERROR] JSON decode failed: {str(e)}")
                return JsonResponse({"error": f"JSON decode error: {str(e)}"}, status=400)

            tasks_to_update = data.get("tasks", [])
            if not isinstance(tasks_to_update, list):
                print("❌ [ERROR] Invalid tasks format!")
                return JsonResponse({"error": "Invalid tasks format"}, status=400)

            if not tasks_to_update:
                print("❌ [ERROR] Empty task list!")
                return JsonResponse({"error": "Empty task list"}, status=400)

            username = request.user.username
            password = settings.EGROUPWARE_CREDENTIALS.get('password')
            api_url = settings.EGROUPWARE_API_URL
            headers = {"Content-Type": "application/json"}
            errors = []
            parent_task_ids = set()

            for task in tasks_to_update:
                task_id = task.get("id")
                if not task_id:
                    continue

                payload = {
                    "progress": task.get("progress", "needs-action"),
                    "percentComplete": task.get("percentComplete", 0)
                }

                response = requests.patch(f"{api_url}/{username}/infolog/{task_id}",
                                          json=payload, auth=(username, password), headers=headers)

                if response.status_code != 204:
                    errors.append(task_id)
                else:
                    # ✅ Debug log kiểm tra response
                    task_url = f"{api_url}/{username}/infolog/{task_id}"
                    get_headers = {'Accept': 'application/pretty+json'}
                    print(f"🔹 Fetching updated task info: {task_url}")
                    
                    response = requests.get(task_url, auth=(username, password), headers=get_headers)
                    print(f'Response: {response.text}, status code: {response.status_code}')

                    if response.status_code != 200:
                        print(f"❌ [ERROR] Failed to fetch updated task {task_id}, status {response.status_code}")
                        continue

                    try:
                        task_info = response.json()
                        print(f"✅ Task info fetched: {task_info}")  # Log nội dung JSON

                        if "relatedTo" in task_info:
                            for parent_uid, relation in task_info["relatedTo"].items():
                                if relation["relation"] == "parent":
                                    parent_task_id = parent_uid.split("-")[1]
                                    parent_task_ids.add(parent_task_id)
                    except json.JSONDecodeError as e:
                        print(f"❌ [ERROR] JSON decode failed for task {task_id}: {str(e)}")
                        continue

            for parent_task_id in parent_task_ids:
                new_percent = calculate_parent_completion(parent_task_id, username, password)
                parent_payload = {
                    "percentComplete": new_percent,
                    "progress": "completed" if new_percent == 100 else "in-progress"
                }
                requests.patch(f"{api_url}/{username}/infolog/{parent_task_id}",
                               json=parent_payload, auth=(username, password), headers=headers)

            if errors:
                return JsonResponse({"error": f"Failed to update tasks: {errors}"}, status=400)

            return JsonResponse({"message": "Tasks updated successfully"})

        except Exception as e:
            print(f"❌ [ERROR] Unknown error: {str(e)}")
            return JsonResponse({"error": f"Unknown error: {str(e)}"}, status=500)
    
    return JsonResponse({"error": "Method not allowed"}, status=405)

def calculate_parent_completion(parent_task_id, username, password, all_tasks=None):
    """Tính toán % hoàn thành của task cha dựa trên sub-task"""

    if not all_tasks:
        api_url = f"{settings.EGROUPWARE_API_URL}/{username}/infolog/"
        headers = {"Accept": "application/pretty+json"}
        response = requests.get(api_url, auth=(username, password), headers=headers)

        if response.status_code != 200:
            print(f"❌ [ERROR] Can't fetch all tasks! {response.status_code}")
            return 0

        all_tasks = response.json().get("responses", {})

    # Tìm tất cả sub-task của task cha
    sub_tasks = [
        {
            "id": task_id,
            "title": t["title"],
            "progress": t["progress"],
            "percentComplete": t.get("percentComplete", 0),
        }
        for task_id, t in all_tasks.items()
        if "relatedTo" in t and any(
            relation["relation"] == "parent" and parent_task_id in uid
            for uid, relation in t["relatedTo"].items()
        )
    ]

    if not sub_tasks:
        print(f"⚠️ [WARNING] Task parent {parent_task_id} has no sub-task.")
        return 0  # Nếu không có sub-task, % hoàn thành = 0

    completed_count = sum(1 for sub in sub_tasks if sub["progress"] == "completed")
    percent_complete = int((completed_count / len(sub_tasks)) * 100)

    print(f"✅ [INFO] Task parent {parent_task_id} has {completed_count}/{len(sub_tasks)} sub-task completed. -> {percent_complete}%")

    return percent_complete

def create_task_on_egroupware(request, title, egroupware_group_id, description, parent_uid=None):
    """
    Gửi request để tạo Task hoặc Sub-task trên EGroupware với thông tin nhóm chính xác.
    """

    API_URL = settings.EGROUPWARE_API_URL
    username = request.user.username
    password = settings.EGROUPWARE_CREDENTIALS.get('password')

    api_url = f"{API_URL}/{username}/infolog/"

    headers = {
        "Content-Type": "application/json",
        "Prefer": "return=representation",
        "Accept": "application/pretty+json"
    }

    # 🔹 Lấy thời gian hiện tại theo chuẩn UTC, định dạng ISO 8601
    start_time = datetime.now(timezone.utc).isoformat()

    # 🔹 Lấy thông tin nhóm từ ExtendedGroup dựa vào egroupware_group_id
    try:
        group = ExtendedGroup.objects.get(egroupware_group_id=egroupware_group_id)
        group_name = group.group.name  # Lấy tên group
        group_email = group.email_manager  # Lấy email manager
        group_principal_url = f"principals/groups/{group_name.lower()}/"  # Dùng principal-URL
    except ExtendedGroup.DoesNotExist:
        print(f"❌ Group not found for egroupware_group_id = {egroupware_group_id}")
        return None

    # 🔹 Định nghĩa payload
    payload = {
        "title": title,
        "start": start_time,  # Thời gian tạo task
        "timeZone": "Europe/Warsaw",  # Múi giờ
        "description": description,  # Mô tả task
        "priority": 5,  # Độ ưu tiên mặc định
        "participants": [
            {
                "@type": "participant",
                "name": group_name,
                "uri": group_principal_url,  # 🟢 Dùng principal-URL thay vì email
                "email": group_email,
                "kind": "group",
                "roles": {"attendee": True}
            }
        ],
        "status": "confirmed",
        "progress": "needs-action",
    }

    # Nếu có nhiệm vụ cha, thêm `relatedTo` đúng định dạng
    if parent_uid:
        payload["relatedTo"] = {
            parent_uid: {
                "@type": "Relation",
                "relation": "parent"
            }
        }

    print(f"🔹 Sending request to EGroupware: {json.dumps(payload, indent=2)}")

    # 🔹 Gửi request lên EGroupware
    response = requests.post(api_url, auth=(username, password), headers=headers, json=payload)

    print(f"🔹 Response status: {response.status_code}")
    print(f"🔹 Response text: {response.text}")

    # 🔹 Xử lý lỗi JSONDecodeError nếu phản hồi rỗng
    if response.status_code == 201:
        try:
            result = response.json()
            return result.get("uid", None)  # Trả về UID của task vừa tạo
        except json.JSONDecodeError:
            print(f"⚠️ JSONDecodeError but task created successfully.")
            return "Task Created (No JSON Response)"  # Giả lập UID

    else:
        print(f"⚠️ Error creating task: {response.text}")
        return None

def wait_for_task_creation(api_url, auth, task_uid, headers, room_number, max_retries=10, wait_time=5):
    """
    Chờ đợi đến khi task cha xuất hiện trong danh sách EGroupware.
    """
    for i in range(max_retries):
        print(f"⏳ Check if parent task exists... Attempt {i+1}/{max_retries}")

        response = requests.get(api_url, auth=auth, headers=headers)

        if response.status_code == 200:
            try:
                tasks = response.json().get("responses", {})

                # Kiểm tra nếu task cha đã xuất hiện
                for task_url, task in tasks.items():
                    if task.get("uid") == task_uid:
                        print(f"✅ Task parent {task_uid} exists in EGroupware!")
                        return True  

                # 🔹 Nếu chưa tìm thấy, thử tìm theo title
                print("⚠️ Task parent {task_uid} not found, searching by title...")
                title_search_url = f"{api_url}?filters[uid]={task_uid}"
                search_response = requests.get(title_search_url, auth=auth, headers=headers)
                
                if search_response.status_code == 200:
                    task_data = search_response.json().get("responses", {})
                    for task_url, task in task_data.items():
                        if task.get("title") == f"Room {room_number}":
                            found_uid = task.get("uid")
                            print(f"✅ Task parent {found_uid} exists in EGroupware!")
                            return found_uid  # Trả về UID mới

            except json.JSONDecodeError:
                print("⚠️ JSONDecodeError - Response is not valid JSON. Try again...")

        time.sleep(wait_time)

    print(f"❌ Task parent {task_uid} does not exist after {max_retries} retries!")
    return False

def create_checkout_room_task(request, room_number):
    """
    Tạo task cha "Room <room_number>" và sub-task từ "Cleaning vacant rooms"
    """
    extended_group = get_object_or_404(ExtendedGroup, group__name="housekeeping")
    egroupware_group_id = extended_group.egroupware_group_id

    # 🔹 Di chuyển khai báo API_URL, username, password, headers lên đầu
    API_URL = settings.EGROUPWARE_API_URL
    username = request.user.username
    password = settings.EGROUPWARE_CREDENTIALS.get('password')
    headers = {"Accept": "application/pretty+json"}

    # Tạo Task cha
    parent_uid = create_task_on_egroupware(
        request,
        title=f"Room {room_number}",
        egroupware_group_id=egroupware_group_id,
        description=f"Room {room_number}"
    )

    if not parent_uid:
        return f"❌ Error creating Task Room {room_number} on EGroupware!"

    # 🔹 Đợi 5 giây để đảm bảo task cha đã được lưu vào hệ thống
    time.sleep(5)

    # 🔹 Kiểm tra UID bằng GET request trước khi tạo sub-task
    task_check_url = f"{API_URL}/{username}/infolog/"
    response = requests.get(task_check_url, auth=(username, password), headers=headers)

    if response.status_code != 200:
        print(f"❌ Parent Task {parent_uid} not found! Retrying in 5s...")
        time.sleep(5)
        response = requests.get(task_check_url, auth=(username, password), headers=headers)

    # 🔹 Nếu UID vẫn chưa có, thử tìm theo title
    if response.status_code != 200:
        print("⚠️ Task parent not found by UID, searching by title...")
        search_response = requests.get(f"{API_URL}/{username}/infolog/", auth=(username, password), headers=headers)

        if search_response.status_code == 200:
            task_data = search_response.json().get("responses", {})
            for task_url, task in task_data.items():
                if task.get("title") == f"Room {room_number}":
                    parent_uid = task.get("uid")
                    print(f"✅ Found parent task by title: {parent_uid}")
                    break

    # 🔹 Nếu sau 3 lần thử vẫn không tìm thấy UID, báo lỗi
    max_retries = 3
    retry_count = 0
    while response.status_code != 200 and retry_count < max_retries:
        retry_count += 1
        print(f"⚠️ Parent Task not found, retrying ({retry_count}/{max_retries})...")
        time.sleep(5)
        response = requests.get(task_check_url, auth=(username, password), headers=headers)

    if response.status_code != 200:
        return f"❌ Error: Parent task {parent_uid} not found after multiple retries!"

    print(f"✅ Parent Task {parent_uid} confirmed. Proceeding with sub-task creation...")

    # Lấy danh sách sub-task từ TaskTemplate
    sub_tasks = TaskTemplate.objects.filter(task_type="Cleaning vacant rooms")

    for task in sub_tasks:
        subtask_description = f"""
        Task Parent: Room {room_number}
        Area: {task.area}
        Task: {task.name}
        """

        if parent_uid:
            create_task_on_egroupware(
                request,
                title=f"Room {room_number}: {task.name}",
                egroupware_group_id=egroupware_group_id,
                description=subtask_description.strip(),
                parent_uid=parent_uid
            )
        else:
            print(f"⚠️ Skipping sub-task {task.name} because parent task does not exist!")

    return f"✅ Task Room {room_number} and sub-tasks have been created on EGroupware!"
    
@csrf_exempt
@login_required
def create_checkout_task(request):
    if request.method == "POST":
        room_number = request.POST.get("room_number")  # Lấy số phòng từ form
        if room_number:
            result = create_checkout_room_task(request, room_number)  # ✅ Truyền request
            return JsonResponse({"message": result})
        return JsonResponse({"message": "❌ Vui lòng chọn phòng!"}, status=400)

    return JsonResponse({"error": "Invalid request"}, status=400)
