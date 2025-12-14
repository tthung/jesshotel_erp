# Jess ERP (Django) — README

> Hướng dẫn tổng quan cho dự án ERP chạy tại **https://jesshotel.eu/erp**  
> Bao gồm: kiến trúc, cài đặt, cấu hình môi trường, xác thực (OpenID + JWT), chuẩn dùng token để gọi API (`infolog`, `tracker/pm`, `calendar`, `accounts`, `timesheets`/`checktime`), tích hợp **Dotykačka / Dotypos**, **Fakturownia**, **KWHotel** (nếu có), **SMS API**, **Facebook / Google / Instagram**, cùng ví dụ code. Cuối tài liệu có phần triển khai (deploy) và vận hành.

---

## Mục lục

- [1. Kiến trúc & Thành phần](#1-kiến-trúc--thành-phần)
- [2. Yêu cầu hệ thống](#2-yêu-cầu-hệ-thống)
- [3. Thiết lập môi trường](#3-thiết-lập-môi-trường)
- [4. Chạy dự án](#4-chạy-dự-án)
- [5. Xác thực & Ủy quyền](#5-xác-thực--ủy-quyền)
  - [5.1 Đăng nhập OpenID với EGroupware](#51-đăng-nhập-openid-với-egroupware)
  - [5.2 JWT Token cho API](#52-jwt-token-cho-api)
- [6. Chuẩn gọi API nội bộ](#6-chuẩn-gọi-api-nội-bộ)
  - [6.1 Infolog / Task (EGroupware)](#61-infolog--task-egroupware)
  - [6.2 Calendar](#62-calendar)
  - [6.3 Accounts](#63-accounts)
  - [6.4 Timesheets / CheckTime](#64-timesheets--checktime)
  - [6.5 Kanban / Tracker / PM](#65-kanban--tracker--pm)
  - [6.6 NEM (API cho Menu/FOH)](#66-nem-api-cho-menufoh)
- [7. Tích hợp hệ thống ngoài](#7-tích-hợp-hệ-thống-ngoài)
  - [7.1 Dotykačka / Dotypos API v2](#71-dotykačka--dotypos-api-v2)
  - [7.2 Fakturownia](#72-fakturownia)
  - [7.3 KWHotel (nếu sử dụng)](#73-kwhotel-nếu-sử-dụng)
  - [7.4 SMS API (ví dụ SMSAPI.pl)](#74-sms-api-ví-dụ-smsapipl)
  - [7.5 Facebook / Instagram (Meta Graph API)](#75-facebook--instagram-meta-graph-api)
  - [7.6 Google OAuth 2.0](#76-google-oauth-20)
- [8. Deploy tại jesshotel.eu/erp](#8-deploy-tại-jesshoteleuerp)
- [9. Bảo mật & Lưu ý vận hành](#9-bảo-mật--lưu-ý-vận-hành)

---

## 1. Kiến trúc & Thành phần

- **Django** (REST + MVC), Python 3.13 (xem `Dockerfile`).
- Ứng dụng chính (app):
  - `accounts` (người dùng, nhóm, token lưu trong DB).
  - `ssoegw` (đăng nhập **OpenID Connect** với EGroupware).
  - `api` (proxy/adapter tới **Dotykačka**, **Fakturownia**, v.v.).
  - `calendarapp` (lịch nội bộ).
  - `checktime` (chấm công, giờ làm, bảng lương cơ bản).
  - `information` (dashboard, báo cáo).
  - `kanban` (bảng công việc).
  - `nem` (API cho ứng dụng Menu/FOH, thanh toán P24, quản lý bàn, gọi món).
- **Django REST Framework + SimpleJWT** cho API & JWT.
- **MySQL/MariaDB** (thông qua `PyMySQL`).

Cấu trúc URL gốc (trích):  
- Trang tổng quan: `/`  
- ERP apps: `/accounts/`, `/calendarapp/`, `/checktime/`, `/information/`, `/kanban/`, `/nem/`, `/ssoegw/`  
- API gốc: `/api/`  
- JWT: `/api/token/`, `/api/token/refresh/`, `/api/auth/me/`  
- NEM (JWT riêng): `/nem/token/`, `/nem/token/refresh/`, `/nem/me/`

> **Tip:** Xem file `eventcalendar/urls.py` và các `*/urls.py` để cập nhật đường dẫn mới nhất khi phát sinh.

---

## 2. Yêu cầu hệ thống

- Python **3.13** (khuyến nghị theo `Dockerfile`).  
- MySQL/MariaDB.  
- NodeJS (chỉ khi build các assets/tailwind nếu cần).  
- Redis (tùy chọn nếu bổ sung queue/caching).

---

## 3. Thiết lập môi trường

Tạo file `.env` (hoặc biến môi trường hệ thống) cho **tối thiểu** các khóa sau (đặt giá trị thật thay cho placeholder):

```bash
# Django
SECRET_KEY="change_me"
DEBUG="False"
ALLOWED_HOSTS="jesshotel.eu,jesshotel.pl,localhost"

# DB
DATABASE_URL="mysql://USER:PASSWORD@HOST:3306/DBNAME?charset=utf8mb4"

# CORS / CSRF
CSRF_TRUSTED_ORIGINS="https://jesshotel.eu https://jesshotel.pl"

# EGroupware (OpenID)
EGROUPWARE_SERVER_METADATA_URL="https://jesshotel.pl/egroupware/openid/well-known-configuration.php"
EGROUPWARE_CLIENT_ID="your_client_id"
EGROUPWARE_CLIENT_SECRET="your_client_secret"
OAUTH_REDIRECT_URI="https://jesshotel.eu/erp/ssoegw/auth/callback/"

# Dotykačka / Dotypos API v2 (OAuth2)
DOTY_API_BASE="https://api.dotykacka.cz/v2"
DOTY_CLIENT_ID="..."
DOTY_CLIENT_SECRET="..."
DOTY_REDIRECT_URI="https://jesshotel.eu/erp/api/dotykacka/callback"

# Fakturownia
FAKTUROWNIA_BASE="https://YOUR_SUBDOMAIN.fakturownia.pl"
FAKTUROWNIA_API_TOKEN="..."

# Przelewy24 (P24) - dùng trong app NEM
P24_MERCHANT_ID="..."
P24_POS_ID="..."
P24_CRC="..."
P24_API_KEY="..."

# Khác (ví dụ SMSAPI)
SMSAPI_ACCESS_TOKEN="..."
```

> **Tuyệt đối không commit secret lên repo.** Dùng Vault/Secrets Manager nếu có.

Cài đặt Python:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Chạy migration & tạo superuser:

```bash
python manage.py migrate
python manage.py createsuperuser
```

Thu thập static (khi dùng DEBUG=False):

```bash
python manage.py collectstatic --noinput
```

---

## 4. Chạy dự án

### Cách 1 — Docker (khuyến nghị dev nhanh)
```bash
docker build -t jess-erp .
docker run -p 8000:8000 --env-file .env jess-erp
# Mặc định CMD sẽ `python manage.py runserver`
```

### Cách 2 — Local
```bash
# Sau khi tạo .venv và cài requirements
python manage.py runserver 0.0.0.0:8000
```

Ứng dụng mở tại `http://localhost:8000/`.

---

## 5. Xác thực & Ủy quyền

### 5.1 Đăng nhập OpenID với EGroupware

- Dùng **Authlib** để đăng nhập thông qua **OpenID Connect** của EGroupware.
- Quy trình:
  1. Client truy cập `/ssoegw/login/?next=/đường_dẫn_cần_quay_lại`.
  2. Hệ thống redirect tới IdP (EGroupware) để consent.
  3. Callback tại `OAUTH_REDIRECT_URI` nhận **authorization code**, đổi **access_token/refresh_token**.
  4. Lưu thông tin người dùng & gán nhóm/quyền cần thiết.
- Mẫu code (rút gọn):

```python
# ssoegw/views/egroupeware_view.py (rút gọn)
from authlib.integrations.django_client import OAuth
from django.conf import settings

oauth = OAuth()
oauth.register(
    name="egroupware",
    server_metadata_url=settings.EGROUPWARE_SERVER_METADATA_URL,
    client_id=settings.EGROUPWARE_CLIENT_ID,
    client_secret=settings.EGROUPWARE_CLIENT_SECRET,
    client_kwargs={"scope": "openid profile email"},
)

def login_egroupware(request):
    next_url = request.GET.get("next", "/")
    request.session["oauth_next"] = next_url
    return oauth.egroupware.authorize_redirect(
        request, settings.OAUTH_REDIRECT_URI, state=next_url
    )

def auth_callback(request):
    token = oauth.egroupware.authorize_access_token(request)
    # TODO: create/get user, login(), persist tokens (UserToken model), redirect
```

> Sau khi đăng nhập, có thể cấp **JWT** nội bộ hoặc tái sử dụng token lưu trong `accounts.UserToken` để gọi các API proxy cần thiết.

### 5.2 JWT Token cho API

- **Đầu cuối**:
  - ERP chung: `POST /api/token/` ; refresh: `POST /api/token/refresh/` ; thông tin: `GET /api/auth/me/`
  - NEM: `POST /nem/token/` ; refresh: `POST /nem/token/refresh/` ; `GET /nem/me/`
- **Ví dụ** (đăng nhập và gọi API):
```bash
# Lấy JWT (ERP)
curl -X POST https://jesshotel.eu/erp/api/token/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"USER","password":"PASS"}'

# Dùng token để gọi một endpoint cần xác thực
curl https://jesshotel.eu/erp/api/tasks/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

---

## 6. Chuẩn gọi API nội bộ

> Tất cả API cần `Authorization: Bearer <JWT>` trừ khi được chỉ rõ public. Trả về JSON, phân trang mặc định `page_size=100`.

### 6.1 Infolog / Task (EGroupware)

- `GET /api/tasks/` — danh sách task (hỗ trợ lọc theo trạng thái).
- `GET /api/fetch-tasks/` — đồng bộ/lấy mới từ EGroupware.
- `GET /api/fetch-subtasks/<task_id>/`
- `POST /api/add-task/` — tạo task.
- `POST /api/batch-update-tasks/` — cập nhật hàng loạt.
- `POST /api/create-checkout-task/` — tạo task “checkout”.

**Ví dụ**:
```bash
curl https://jesshotel.eu/erp/api/add-task/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"title":"Fix AC 203","percentComplete":0,"progress":"not-started"}'
```

### 6.2 Calendar

Một số đầu cuối từ `calendarapp/urls.py` (trích):
- `GET /calendarapp/fetch-calendar-events/`
- `POST /calendarapp/create-event`
- `POST /calendarapp/next-week/<event_id>/`, `next-day/...`
- `GET /calendarapp/all-event-list/`, `running-event-list/`, `upcoming-event-list/`, `completed-event-list/`
- `GET /calendarapp/event-details/<pk>/`, `POST /calendarapp/edit-event/<pk>/`

### 6.3 Accounts

- `GET /accounts/user/` — danh sách người dùng.
- `POST /accounts/add-user-register/`, `POST /accounts/edit-user-register/<pk>/`
- `GET /accounts/get-user-info/<pk>/`
- `GET /accounts/event-log/` — nhật ký hoạt động.

### 6.4 Timesheets / CheckTime

- `POST /checktime/checkin/`, `POST /checktime/checkout/`
- `GET /checktime/working-hours/` — tổng hợp giờ làm.
- `GET /checktime/get-user-events/`
- `POST /checktime/add-checktime/` — **thêm thủ công** bản ghi checkin/checkout.  
  > **Lưu ý nghiệp vụ:** mỗi lần thêm dữ liệu **CheckTime** phải **tạo kèm 1 EventLog**; danh sách **Event** để chọn lấy theo `participants__user=user` (không phải `event.user`).  
  > Quy tắc tách dòng ở `working_hours` đã cho phép checkout trễ đến **05:00**, nhưng từng có lỗi tách sai (đã sửa, cần kiểm thử khi thay đổi).
- Phê duyệt & lương: `employees-working-today/`, `salary-calculation-view/`, `update-salary/`, `pending-approve/`, `action-approve/`.

### 6.5 Kanban / Tracker / PM

- `GET /kanban/board/` (mặc định) và `GET /kanban/board/<slug>/`
- `POST /kanban/board/card/create/`, `POST /kanban/board/card/move/`
- CRUD thẻ/cột: `column/create`, `column/reorder`, `card/detail/<id>`, `card/update/<id>`, `card/delete/<id>`.

### 6.6 NEM (API cho Menu/FOH)

- JWT: `POST /nem/token/`, `POST /nem/token/refresh/`, `GET /nem/me/`.
- Tài nguyên (DRF Router): `locations/`, `restaurants/`, `tables/`, `discounts/`, `dotykacka-tables/`.
- Đồng bộ POS & order:
  - `GET /nem/dotykacka-product-list/`, `GET /nem/dotykacka-category-list/`
  - `POST /nem/create-order-to-pos/<table_id>/`
  - `POST /nem/add-new-items-to-pos-order/<table_id>/`
  - `POST /nem/issue-and-pay-order/<table_id>/`
  - `POST /nem/cancel-order/<table_id>/`
  - `GET /nem/table-order-detail/<table_id>/`
  - `POST /nem/apply-discount/<table_id>/`
  - Claim/unclaim bàn, tạo QR: `table-qr/<id>/`, `table-qr/by-name/<name>/`, `claim-table/<id>/`, `unclaim-table/<id>/`
- Thanh toán P24: `pay-bill/<table_id>/`, `payment-status/`, `payment-return/`, `p24-manual-finalize/`.

**Ví dụ gọi từ FE** (fetch):
```js
const res = await fetch('/erp/nem/token/', {
  method: 'POST',
  headers: {'Content-Type':'application/json'},
  body: JSON.stringify({username, password})
});
const { access } = await res.json();
const me = await fetch('/erp/nem/me/', { headers: { Authorization: `Bearer ${access}` } });
```

---

## 7. Tích hợp hệ thống ngoài

### 7.1 Dotykačka / Dotypos API v2

- Tài liệu chính thức: docs **API v2** và hướng dẫn **Authorization** (Bearer token).  
- Quy trình:
  1. Đăng ký ứng dụng để nhận `client_id/secret` và **key test** (license dev).
  2. Triển khai **OAuth2** để lấy Access Token theo **cloudId**.
  3. Gọi endpoint kèm `Authorization: Bearer <AccessToken>`.
- Ví dụ (Python):
```python
import requests
base = "https://api.dotykacka.cz/v2"
cloud = 123456
headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}
r = requests.get(f"{base}/clouds/{cloud}/products", headers=headers, timeout=30)
r.raise_for_status()
print(r.json())
```
- Tham khảo: Authorization & API Guides (Etag, entities).

> Nguồn: Dotypos/Dotykačka docs (Authorization, Getting started).

### 7.2 Fakturownia

- Cách dùng: **API token** cấp trong `Settings → Account settings → Integration → API authorization code`.
- Gọi REST theo subdomain công ty, tham số `api_token` hoặc Header `Authorization: Bearer`.
- Ví dụ tạo hóa đơn (cURL rút gọn):
```bash
curl https://YOUR.fakturownia.pl/invoices.json \
 -H 'Accept: application/json' -H 'Content-Type: application/json' \
 -d '{ "api_token": "API_TOKEN",
       "invoice": { "kind":"vat", "sell_date":"2025-10-04",
                    "issue_date":"2025-10-04", "payment_to":"2025-10-11",
                    "buyer_name":"Client SA",
                    "positions":[{"name":"Coffee","tax":23,"total_price_gross":10.23,"quantity":1}] }}'
```

### 7.3 KWHotel (nếu sử dụng)

- KWHotel có API nội bộ/Booking Engine. Tài liệu yêu cầu giấy phép module liên quan.  
- Điểm vào phổ biến (ví dụ **BE 0.47**): `GET /api/v2/open/offers/shortstay/{hash}` …  
- Liên hệ nhà cung cấp để nhận tài liệu & khóa thử nghiệm phù hợp.

### 7.4 SMS API (ví dụ SMSAPI.pl)

- Dùng **Bearer token**. Ví dụ gửi SMS nhanh (cURL):
```bash
curl -X POST "https://api.smsapi.pl/sms.do" \
  -H "Authorization: Bearer $SMSAPI_ACCESS_TOKEN" \
  -d "to=48123123123&message=Hello%20Jess&from=JESS"
```

### 7.5 Facebook / Instagram (Meta Graph API)

- **Instagram Graph API** dùng cho **Business/Creator** (qua **Facebook/Meta app**).  
- Quy trình tổng quát:
  1. Tạo **Meta App** → bật sản phẩm Instagram / Facebook Login.
  2. Liên kết **Facebook Page** với **Instagram Professional**.
  3. Lấy **User/Page Token** → đổi **Long-Lived Token**.
  4. Gọi Graph API (`https://graph.facebook.com/v{ver}/...`) hoặc `graph.instagram.com` tùy trường hợp.
- Ví dụ (lấy media IG User — cURL minh họa):
```bash
curl "https://graph.facebook.com/v19.0/{ig_user_id}/media?fields=id,caption,media_type,media_url,timestamp&access_token=LL_ACCESS_TOKEN"
```

### 7.6 Google OAuth 2.0

- **Authorization Code Flow** cho server-side web app: đổi **code** lấy `access_token`/`refresh_token`, lưu bảo mật, dùng để gọi các Google API (Drive, Calendar…).  
- Tài liệu chính thức: xem phần “Using OAuth 2.0 for Web Server Applications”.

---

## 8. Deploy tại jesshotel.eu/erp

- **Web server**: Nginx proxy → Gunicorn/Uvicorn hoặc `runserver` (dev).  
- Bước cơ bản:
  1. Sao chép code & `.env` lên server.
  2. Cài đặt deps hoặc build Docker image.
  3. Chạy migrate + collectstatic.
  4. Chạy app như service (systemd) hoặc Docker/Compose.
- **Nginx (mẫu)**:
```nginx
server {
  server_name jesshotel.eu;
  location /erp/static/ { alias /srv/jess-erp/static/; }
  location /erp/media/ { alias /srv/jess-erp/media/; }
  location /erp/ {
    proxy_pass http://127.0.0.1:8000/;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
  }
}
```
- **HTTPS**: cấu hình TLS (Let’s Encrypt).  
- **Giám sát**: `pm2`/`systemd`, logrotate, backup DB, cảnh báo lỗi.

---

## 9. Bảo mật & Lưu ý vận hành

- Bật `DEBUG=False` trên production.  
- Bảo vệ SECRET_KEY, OAuth client secret, tokens.  
- Giới hạn CORS/CSRF theo domain.  
- Rà soát quyền nhóm/người dùng sau khi đăng nhập OpenID.  
- **CheckTime**: ghi EventLog khi thêm thủ công; kiểm thử quy tắc tách ca (đến 05:00).  
- Theo dõi hạn token cho Dotykačka, Fakturownia, Meta/Google; cài cron/worker refresh nếu cần.

---

### Tài liệu tham khảo nhanh (link ngoài)

- Dotykačka / Dotypos API v2 — Authorization & Guides  
- Fakturownia API — endpoints hóa đơn/khách hàng/kho  
- KWHotel Booking Engine API (yêu cầu module)  
- SMSAPI REST  
- Google OAuth 2.0 (Web Server)  
- Instagram Graph API / Meta Developers
