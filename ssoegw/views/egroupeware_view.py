# Create your views here.
from authlib.integrations.django_client import OAuth
import oauthlib
from django.http import JsonResponse, HttpResponseRedirect
from django.conf import settings
from django.contrib import messages
from django.utils.timezone import localtime, now, timedelta
from django.shortcuts import render
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
import re
import requests
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry
import jwt
from jwt import PyJWKClient
from accounts.models import User, UserToken
from ssoegw.models import Infolog, InfologParticipant, Employee, Address, EmailAlias, UserRole, InfologParticipantRoles, InfologLink
from ssoegw.tables import InfologTable, InfologLinkTable
from ssoegw.forms import InfologForm, InfologLinkFileUploadForm
from urllib.parse import quote

oauth = OAuth()

oauth.register(
    name='egroupware',
    client_id= settings.EGROUPWARE_CLIENT_ID,
    client_secret= settings.EGROUPWARE_CLIENT_SECRET,
    server_metadata_url= settings.EGROUPWARE_SERVER_METADATA_URL,
    client_kwargs={
        'scope': 'openid basic email phone address profile roles groups email_aliases',
        'prompt': 'consent'
    },
    client_auth_method='client_secret_basic',
)

def login_egroupware(request):
    # Lấy URL `next` từ query string hoặc sử dụng URL mặc định
    next_url = request.GET.get('next', settings.LOGIN_REDIRECT_URL)
    
    # Lưu `next` vào session
    request.session['oauth_next'] = next_url
    
    # Tạo URL callback
    redirect_uri = settings.OAUTH_REDIRECT_URI
    print(f"Redirect URI: {redirect_uri}")
    
    # Gửi state trong authorize_redirect
    return oauth.egroupware.authorize_redirect(request, redirect_uri, state=next_url)

# Xử lý callback sau khi xác thực
def auth_callback(request):
    try:
        print(f"Request GET params: {request.GET}")
        # Lấy token từ server OAuth
        print(f"State received: {request.GET.get('state')}")
        
        next_url = request.session.pop('oauth_next', settings.LOGIN_REDIRECT_URL)
        print(f"Next URL in auth_callback: {next_url}")
        
        # Kiểm tra lỗi trong GET params trước khi gọi authorize_access_token
        if 'error' in request.GET:
            error = request.GET.get('error')
            if error == 'access_denied':
                error_description = request.GET.get('error_description', 'Access denied')
                hint = request.GET.get('hint', '')
                return JsonResponse({
                    'error-3': 'Access denied',
                    'details': f"{error_description} ({hint})",
                    'message': 'Please try again and accept the required permissions.'
                }, status=403)
    
        token = oauth.egroupware.authorize_access_token(request)
        print("Token received:", token)
        
        if not token or 'access_token' not in token:
            return JsonResponse({'error-1': 'Invalid token response'}, status=400)
        
        if 'expires_in' in token and token['expires_in'] < 60:
            refresh_token(request)  # Làm mới token nếu sắp hết hạn

        # Lấy thông tin người dùng từ token
        access_token = token['access_token']
        user_info = get_user_info(access_token)
        print("User info received:", user_info)
        
        if 'error' in user_info:
            return JsonResponse(user_info, status=400)
        
        if not user_info or 'email' not in user_info:
            return JsonResponse({'error': 'No email in user_info'}, status=400)

        username = user_info['preferred_username']
        email = user_info['email']
        name = user_info.get('name', f"User_{username}")

        # Tạo hoặc cập nhật User
        user, created = User.objects.update_or_create(
            username=username,
            defaults={
                'email': email,
                'name': name,
                'is_active': True,
            }
        )
        
        # Lưu token vào UserToken
        UserToken.objects.update_or_create(
            user=user,
            defaults={
                'access_token': token['access_token'],
                'refresh_token': token.get('refresh_token'),
                'expires_at': now() + timedelta(seconds=token['expires_in']),
            }
        )
        
        login(request, user)
        
        request.session['access_token'] = access_token
        request.session['userinfo'] = user_info
        
        # Cập nhật hoặc tạo mới Employee
        employee, created = Employee.objects.update_or_create(
            user=user,
            defaults={
                'email_verified': user_info.get('email_verified', False),
                'phone_number': user_info.get('phone_number', ''),
                'phone_number_verified': user_info.get('phone_number_verified', False),
                'family_name': user_info.get('family_name', ''),
                'given_name': user_info.get('given_name', ''),
                'middle_name': user_info.get('middle_name', ''),
                'nickname': user_info.get('nickname', ''),
                'profile': user_info.get('profile', ''),
                'picture': user_info.get('picture', ''),
                'website': user_info.get('website', ''),
                'gender': user_info.get('gender', ''),
                'birthdate': user_info.get('birthdate', None),
                'zoneinfo': user_info.get('zoneinfo', ''),
                'locale': user_info.get('locale', ''),
                'updated_at': user_info.get('updated_at', None),
            }
        )
        
        # Xử lý quyền dựa trên roles
        is_admin = False
        is_manager = False
        is_user = False
        # Xử lý quyền dựa trên roles
        if 'roles' in user_info:
            employee.roles.clear()  # Xóa tất cả các role cũ
            for role_name in user_info['roles']:
                role, _ = UserRole.objects.update_or_create(name=role_name)
                employee.roles.add(role)
                if role_name.lower() == 'admin':
                    is_admin = True
                    is_manager = True
                    is_user = True
                elif role_name.lower() == 'manager':
                    is_manager = True
                    is_user = True
                elif role_name.lower() == 'user':
                    is_user = True
                    
        # Lưu các nhóm (groups)
        if 'groups' in user_info:
            employee.groups.clear()  # Xóa tất cả các group cũ
            for group_name in user_info['groups']:
                group, _ = Group.objects.update_or_create(name=group_name)
                employee.groups.add(group)
                user.groups.add(group) if group else None
                # Gán quyền dựa trên group
                if group_name.lower() == 'admins':
                    is_admin = True
                    is_manager = True
                    is_user = True
                elif group_name.lower() == 'manager':
                    is_manager = True
                    is_user = True
                else:
                    is_user = True
                
        # Cập nhật quyền is_superuser nếu là admin
            user.is_superuser = is_admin
            user.is_manager = is_manager
            user.is_staff = is_user
            user.save()

        # Lưu các email alias
        if 'email_aliases' in user_info:
            employee.email_aliases.clear()  # Xóa tất cả các email alias cũ
            for alias in user_info['email_aliases']:
                email_alias, _ = EmailAlias.objects.get_or_create(alias=alias, user=user)
                employee.email_aliases.add(email_alias)

        # Lấy đường dẫn `next` hoặc chuyển về dashboard mặc định
        return HttpResponseRedirect(next_url)
    
    except oauthlib.oauth2.rfc6749.errors.AccessDeniedError as e:
        print(f"Access Denied Error: {e}")
        return JsonResponse({'error-3': 'Access denied by server', 'details': str(e)}, status=403)
    except Exception as e:
        print(f"Auth Callback Error: {e}")
        return JsonResponse({'error-3': str(e)}, status=400)

# Trang dashboard hiển thị thông tin user
def get_user_info(token):
    url = 'https://jesshotel.pl/egroupware/openid/endpoint.php/userinfo'
    headers = {'Authorization': f'Bearer {token}'}
    session = requests.Session()
    retry_strategy = Retry(total=3, backoff_factor=1)
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    try:
        response = session.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"Error fetching user info: {e}")
        return {'error-4': 'Failed to fetch user info', 'details': str(e)}


def dashboard(request):
    token = request.session.get('access_token')
    if not token:
        return JsonResponse({'error-5': 'User not authenticated'}, status=401)

    user_info = get_user_info(token)
    return JsonResponse(user_info)

def refresh_token(request):
    try:
        token = oauth.egroupware.refresh_token(request)
        if 'access_token' in token:
            request.session['access_token'] = token['access_token']
            return True
    except Exception as e:
        print(f"Failed to refresh token: {e}")
    return False

def decode_token(token):
    try:
        jwks_url = "https://jesshotel.pl/egroupware/openid/endpoint.php/jwks"
        jwks_client = PyJWKClient(jwks_url)
        
        # Fetch signing key
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        
        # Decode and verify token
        decoded_token = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience="jesshotel",
            issuer="https://jesshotel.pl",
        )
        return decoded_token
    except Exception as e:
        print(f"Error decoding token: {e}")
        raise

def get_infolog_entries_basic_auth(username, password, filters=None):
    url = f'https://jesshotel.pl/egroupware/groupdav.php/infolog/'
    headers = {
        'Accept': 'application/json',
    }
    params = filters if filters else {}

    try:
        response = requests.get(url, headers=headers, params=params, auth=(username, password), timeout=30)
        print(f"Request URL: {response.url}")
        print(f"Response Status Code: {response.status_code}")
        print(f"Response Text: {response.text}")

        if response.status_code == 200:
            return response.json()
        else:
            return {'error': f"Error: {response.status_code} - {response.text}"}
    except requests.exceptions.Timeout:
        return {'error': 'Request timed out'}
    except requests.exceptions.RequestException as e:
        return {'error': str(e)}

@login_required
def infolog_list(request):
    username = request.user.username
    password = settings.EGROUPWARE_CREDENTIALS['password']
    
    filters = request.GET.dict()
    infolog_entries = get_infolog_entries_basic_auth(username, password, filters)
    if 'error' in infolog_entries:
        messages.error(request, infolog_entries['error'])
        infolog_entries = {'responses': {}}

    save_infologs(infolog_entries)

    queryset = Infolog.objects.prefetch_related('infolog_participants').all()

    # Tạo bảng từ queryset
    table = InfologTable(queryset)
    form = InfologForm()
    # return JsonResponse(infolog_entries, safe=False)
    return render(request, 'ssoegw/infolog_list.html', {'table': table, 'form': form})


def save_participants(participants_data):
    participants = []
    for participant_id, data in participants_data.items():
        # Lưu hoặc cập nhật vai trò
        participant_roles = []

        # Lưu vai trò 'owner' nếu có
        if data.get("roles", {}).get("owner", False):
            role, _ = InfologParticipantRoles.objects.get_or_create(name="owner", defaults={"is_owner": True, "is_attendee": True})
            participant_roles.append(role)
        
        # Lưu vai trò 'attendee' nếu có
        if data.get("roles", {}).get("attendee", False):
            role, _ = InfologParticipantRoles.objects.get_or_create(name="attendee", defaults={"is_owner": False, "is_attendee": True})
            participant_roles.append(role)

        # Lưu hoặc cập nhật Participant
        participant, _ = InfologParticipant.objects.update_or_create(
            participant_id=participant_id,
            defaults={
                "name": data.get("name"),
                "email": data.get("email"),
                "kind": data.get("kind"),
            },
        )
        
        # Gán các role vào participant
        participant.roles.set(participant_roles)
        participant.save()

        participants.append(participant)
    return participants


def save_infologs(json_data):
    responses = json_data.get("responses", {})
    for path, data in responses.items():
        # Trích xuất ID từ khóa (ví dụ: /infolog/142 -> 142)
        infolog_id_match = re.search(r'/infolog/(\d+)', path)
        if not infolog_id_match:
            continue  # Bỏ qua nếu không tìm thấy ID
        infolog_id = infolog_id_match.group(1)

        # Lưu hoặc cập nhật participants
        participants_data = data.get("participants", {})
        participants = save_participants(participants_data)

        # Thêm hoặc cập nhật Infolog
        infolog, _ = Infolog.objects.update_or_create(
            infolog_id=infolog_id,
            defaults={
                "uid": data.get("uid"),
                "created": data.get("created"),
                "title": data.get("title"),
                "prod_id": data.get("prodId"),
                "start": data.get("start"),
                "due": data.get("due"),
                "show_without_time": data.get("showWithoutTime", False),
                "time_zone": data.get("timeZone"),
                "description": data.get("description"),
                "status": data.get("status"),
                "progress": data.get("progress"),
                "priority": data.get("priority"),
                "privacy": data.get("privacy"),
                "infolog_type": data.get("egroupware.org:type"),
                "percent_complete": data.get("percentComplete"),
            },
        )
        # Cập nhật participants
        infolog.infolog_participants.set(participants)
        infolog.save()



def post_infolog_to_egroupware(username, password, payload):
    url = f'https://jesshotel.pl/egroupware/groupdav.php/{username}/infolog/'
    headers = {
        'Accept': 'application/json',
        'Content-Type': 'application/json',
    }

    try:
        response = requests.post(url, headers=headers, json=payload, auth=(username, password))
        print(f"Request Payload: {payload}")
        print(f"Response Status Code: {response.status_code}")
        print(f"Response Headers: {response.headers}")
        print(f"Response Content: {response.text.strip()}")

        if response.status_code == 201:
            location_header = response.headers.get('Location')
            if location_header:
                uid = location_header.split('/')[-1]
                return {"uid": uid}  # Trả về UID
            else:
                raise Exception("Empty response and no Location header")
        else:
            raise Exception(f"API Error: {response.status_code} - {response.text}")
    except requests.RequestException as e:
        raise Exception(f"Error connecting to EGroupware: {str(e)}")
    

def create_infolog_on_egroupware(infolog):
    username = request.user.username
    password = settings.EGROUPWARE_CREDENTIALS['password']
    
    start = localtime(infolog.start).isoformat() if infolog.start else None
    due = localtime(infolog.due).isoformat() if infolog.due else None
    
    PRIORITY_DJANGO_TO_EGW = {
        0: 9,  # Low (EGroupware = 9)
        1: 1,  # Urgent (EGroupware = 1)
        5: 3,  # High (EGroupware = 3)
        9: 0,  # Normal (EGroupware = 0)
    }

    payload = {
        "title": infolog.title,
        "start": start,
        "timeZone": infolog.time_zone,
        "due": due,
        "description": infolog.description,
        "priority": PRIORITY_DJANGO_TO_EGW.get(infolog.priority, 9),
        "privacy": infolog.privacy,
        "egroupware.org:type": infolog.infolog_type,
    }
    
    infolog_entries = post_infolog_to_egroupware(username, password, payload)
    return infolog_entries

def update_infolog_on_egroupware(username, password, infolog_id, data):
    url = f'https://jesshotel.pl/egroupware/groupdav.php/{username}/infolog/{infolog_id}'
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
    }
    try:
        response = requests.put(url, headers=headers, json=data, auth=(username, password))
        print(f"Request URL: {url}")
        print(f"Payload: {data}")
        print(f"Response Status Code: {response.status_code}")
        print(f"Response Text: {response.text}")
        if response.status_code == 204:  # Updated successfully
            return {'success': True, 'message': 'Resource updated'}
        elif response.status_code == 201:  # New resource created
            return {'success': True, 'message': 'New resource created'}
        else:
            return {'success': False, 'error': f"Error: {response.status_code} - {response.text}"}
    except requests.RequestException as e:
        return {'success': False, 'error': str(e)}

def edit_infolog_on_egroupware(infolog_id, infolog):
    username = request.user.username
    password = settings.EGROUPWARE_CREDENTIALS['password']
    
    start = localtime(infolog.start).isoformat() if infolog.start else None
    due = localtime(infolog.due).isoformat() if infolog.due else None
    
    PRIORITY_DJANGO_TO_EGW = {
        0: 9,  # Low (EGroupware = 9)
        1: 1,  # Urgent (EGroupware = 1)
        5: 3,  # High (EGroupware = 3)
        9: 0,  # Normal (EGroupware = 0)
    }

    data = {
        "@type": infolog.infolog_type,
        "uid": infolog.uid,
        "title": infolog.title,
        "start": start,
        "timeZone": infolog.time_zone,
        "due": due,
        "description": infolog.description,
        "priority": PRIORITY_DJANGO_TO_EGW.get(infolog.priority, 9),
        "privacy": infolog.privacy,
    }
    
    infolog_entries = update_infolog_on_egroupware(username, password, infolog_id, data)
    return infolog_entries

def get_infolog_links_by_id(username, password, infolog_id, filters=None):
    """
    Gọi API để lấy danh sách links cho một infolog_id cụ thể.
    """
    url = f'https://jesshotel.pl/egroupware/groupdav.php/infolog/{infolog_id}/links/'
    headers = {
        'Accept': 'application/json',
    }
    params = filters if filters else {}

    try:
        response = requests.get(url, headers=headers, params=params, auth=(username, password), timeout=30)
        print(f"Request URL: {response.url}")
        print(f"Response Status Code: {response.status_code}")
        print(f"Response Text: {response.text}")
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Error fetching links for infolog_id {infolog_id}: {response.status_code}")
            return {'error': f"Error {response.status_code}: {response.text}"}
    except requests.exceptions.Timeout:
        print(f"Request timed out for infolog_id {infolog_id}")
        return {'error': 'Request timed out'}
    except requests.exceptions.RequestException as e:
        print(f"Request error for infolog_id {infolog_id}: {str(e)}")
        return {'error': str(e)}

@login_required
def infolog_links_list(request):
    """
    Lấy danh sách links cho tất cả Infolog và hiển thị trong giao diện.
    """
    username = request.user.username
    password = settings.EGROUPWARE_CREDENTIALS['password']

    infologs = Infolog.objects.all()
    for infolog in infologs:
        infolog_id = infolog.infolog_id
        if not infolog_id:
            continue  # Bỏ qua nếu không có infolog_id

        # Gọi API để lấy links cho infolog_id
        filters = request.GET.dict()
        links_data = get_infolog_links_by_id(username, password, infolog_id, filters)

        # Kiểm tra nếu API trả về lỗi
        if 'error' in links_data:
            messages.error(request, f"Infolog ID {infolog_id}: {links_data['error']}")
            continue

        # Lưu links vào database nếu dữ liệu hợp lệ
        if links_data:
            responses = links_data.get("responses", {})
            if isinstance(responses, dict):
                save_links(infolog, responses)
            else:
                print(f"Unexpected format for Infolog ID {infolog_id}: 'responses' is not a dictionary")

    # Lấy tất cả các links đã lưu để hiển thị
    table = InfologLinkTable(InfologLink.objects.all())
    form = InfologLinkFileUploadForm()
    return render(request, 'ssoegw/infolog_links_list.html', {'table': table, 'form': form})

def save_links(infolog, links_data):
    """
    Lưu hoặc cập nhật các links liên quan đến một infolog cụ thể.
    """
    for link_path, link_data in links_data.items():
        # Trích xuất link ID từ path nếu có
        link_id_match = re.search(r'/links/([-]?\d+)', link_path)
        link_id = link_id_match.group(1) if link_id_match else None

        # Lưu hoặc cập nhật link
        InfologLink.objects.update_or_create(
            link_id=link_id,
            infolog=infolog,
            defaults={
                "href": link_data.get("href"),
                "content_type": link_data.get("contentType"),
                "title": link_data.get("title"),
                "egroupware_org_app": link_data.get("egroupware.org-app"),
                "egroupware_org_id": link_data.get("egroupware.org-id"),
                "size": link_data.get("size"),
            },
        )

def upload_file_to_infolog_on_egroupware(request, infolog_id, file, filename):
    """
    Upload file lên Infolog thông qua API của EGroupware.
    """
    username = request.user.username
    password = settings.EGROUPWARE_CREDENTIALS['password']
    print(f"username: {username}")
    print(f"Infolog ID: {infolog_id}")
    print(f"File: {file}")
    print(f"Filename: {filename}")
    
    filename_clean = re.sub(r'\s+', '_', filename.lower())

    url = f'https://jesshotel.pl/egroupware/groupdav.php/{username}/infolog/{infolog_id}/{filename_clean}'
    headers = {
        'Accept': 'application/json',
        "Content-Type": file.content_type,
        # "Content-Disposition": f'attachment; filename="{filename}"',
    }

    print(f"URL: {url}")
    print(f"Headers: {headers}")
    print(f"File size: {file.size}")

    try:
        # Gửi file qua API
        response = requests.put(
            url,
            headers=headers,
            data=file.read(),  # Đọc nội dung của file
            auth=(username, password),
            timeout=30,  # Timeout để tránh treo request
        )

        print(f"Response status code: {response.status_code}")
        print(f"Response headers: {response.headers}")
        print(f"Response text: {response.text}")
        
        if response.status_code in [200, 204]:
            location_header = response.headers.get('Location', '')
            
            # Nếu có Location header (chuẩn), thì dùng
            if location_header:
                uid = location_header.split('/')[-1]
                return {
                    "uid": uid,
                    'success': True,
                    'message': f"{response.status_code}: File uploaded successfully.",
                    'location': location_header
                }
            # Nếu không có location nhưng vẫn là 200 → kiểm tra body rỗng hay không
            elif not response.text.strip():  # nội dung rỗng, có thể là thành công
                return {
                    'success': True,
                    'message': f"{response.status_code}: File uploaded successfully (no Location header)."
                }
            else:
                # Có nội dung nhưng không Location → trả về để bạn debug thêm
                return {
                    'success': True,
                    'message': f"{response.status_code}: File uploaded successfully (body present).",
                    'body': response.text
                }
        else:
            raise Exception(f"API Error: {response.status_code} - {response.text.strip()}")
    except requests.RequestException as e:
        return {
            'success': False,
            'message': f"Request failed: {str(e)}",
        }