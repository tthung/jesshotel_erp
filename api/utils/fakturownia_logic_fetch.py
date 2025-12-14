from django.db import transaction
from django.utils.dateparse import parse_date, parse_datetime
from django.utils.timezone import now
from django.http import JsonResponse
from decimal import Decimal
from api.models import (VendorConfig, 
                        FakturowniaClient, 
                        FakturowniaProduct, 
                        FakturowniaInvoice, 
                        FakturowniaInvoiceInformation, 
                        FakturowniaInvoicePosition, 
                        FakturowniaWarehouse, 
                        FakturowniaWarehouseDocument, 
                        FakturowniaWarehouseAction, 
                        FakturowniaDepartment,
                        FakturowniaDepartmentAdditional
                        )
import decimal
import requests

def safe_decimal(value):
    """Convert value to Decimal safely, handling empty strings and invalid values"""
    if value is None or value == "":
        return Decimal("0.0")
    try:
        return Decimal(str(value))
    except (ValueError, TypeError, decimal.InvalidOperation):
        return Decimal("0.0")

def safe_int(value):
    """Convert value to integer safely, handling empty strings and invalid values"""
    if value is None or value == "":
        return 0
    try:
        return int(value)
    except (ValueError, TypeError):
        return 0

def parse_iso_date(value):
    if not value:
        return None
    if isinstance(value, str) and "/" in value:
        try:
            return parse_date(value.replace("/", "-"))
        except Exception:
            return None
    return value

def do_fetch_fakturownia_invoices(page=1,date_from="", date_to=""):
    if not date_from:
        date_from = str(now().date())
    if not date_to:
        date_to = str(now().date())

    vendor_config = VendorConfig.objects.get(vendor="fakturownia")
    base_url = vendor_config.base_url
    api_token = vendor_config.api_key
    
    per_page = 100  # Số lượng sản phẩm mỗi lần gọi API
    total_invoices = 0
    
    while True:
        url = f"{base_url}/invoices.json/?period=more&date_from={date_from}&date_to={date_to}&search_date_type=issue_date&income=no&page={page}&per_page={per_page}&api_token={api_token}"
        response = requests.get(url)
        
        if response.status_code != 200:
            print(f"Error Fetching API Fakturownia: {response.status_code}")
            return None
        
        invoices = response.json()
        if not invoices:
            break
        
        for item in invoices:
            FakturowniaInvoice.objects.update_or_create(
                id=item["id"],
                defaults={
                    "user_id": item.get("user_id"),
                    "app": item.get("app"),
                    "number": item.get("number"),
                    "place": item.get("place"),
                    "sell_date": parse_iso_date(item.get("sell_date")),
                    "payment_type": item.get("payment_type"),
                    "price_net": item.get("price_net"),
                    "price_gross": item.get("price_gross"),
                    "currency": item.get("currency"),
                    "status": item.get("status"),
                    "description": item.get("description"),

                    # Seller Info
                    "seller_name": item.get("seller_name"),
                    "seller_tax_no": item.get("seller_tax_no"),
                    "seller_street": item.get("seller_street"),
                    "seller_post_code": item.get("seller_post_code"),
                    "seller_city": item.get("seller_city"),
                    "seller_country": item.get("seller_country"),
                    "seller_email": item.get("seller_email"),
                    "seller_phone": item.get("seller_phone"),
                    "seller_fax": item.get("seller_fax"),
                    "seller_www": item.get("seller_www"),
                    "seller_person": item.get("seller_person"),
                    "seller_bank": item.get("seller_bank"),
                    "seller_bank_account": item.get("seller_bank_account"),
                    "seller_bank_account_id": item.get("seller_bank_account_id"),

                    # Buyer Info
                    "buyer_name": item.get("buyer_name"),
                    "buyer_tax_no": item.get("buyer_tax_no"),
                    "buyer_post_code": item.get("buyer_post_code"),
                    "buyer_city": item.get("buyer_city"),
                    "buyer_street": item.get("buyer_street"),
                    "buyer_first_name": item.get("buyer_first_name"),
                    "buyer_country": item.get("buyer_country"),
                    "buyer_email": item.get("buyer_email"),
                    "buyer_www": item.get("buyer_www"),
                    "buyer_fax": item.get("buyer_fax"),
                    "buyer_phone": item.get("buyer_phone"),
                    "buyer_last_name": item.get("buyer_last_name"),
                    "buyer_note": item.get("buyer_note"),
                    "buyer_person": item.get("buyer_person"),
                    "buyer_bank_account": item.get("buyer_bank_account"),
                    "buyer_bank": item.get("buyer_bank"),
                    "buyer_company": item.get("buyer_company"),
                    "buyer_mobile_phone": item.get("buyer_mobile_phone"),
                    "buyer_tax_no_kind": item.get("buyer_tax_no_kind"),

                    # Invoice details
                    "created_at": item.get("created_at"),
                    "updated_at": item.get("updated_at"),
                    "token": item.get("token"),
                    "kind": item.get("kind"),
                    "kind_text": item.get("kind_text"),
                    "pattern": item.get("pattern"),
                    "pattern_nr": item.get("pattern_nr"),
                    "pattern_nr_m": item.get("pattern_nr_m"),
                    "pattern_nr_d": item.get("pattern_nr_d"),
                    "client_id": item.get("client_id"),
                    "department_id": item.get("department_id"),
                    "payment_to": parse_iso_date(item.get("payment_to")),
                    "paid": item.get("paid"),
                    "lang": item.get("lang"),
                    "issue_date": parse_iso_date(item.get("issue_date")),
                    "price_tax": item.get("price_tax"),
                    "correction": item.get("correction"),
                    "additional_info_desc": item.get("additional_info_desc"),
                    "additional_info": item.get("additional_info"),
                    "product_cache": item.get("product_cache"),
                    "from_invoice_id": item.get("from_invoice_id"),
                    "oid": item.get("oid"),
                    "discount": item.get("discount"),
                    "show_discount": item.get("show_discount"),
                    "sent_time": item.get("sent_time"),
                    "print_time": item.get("print_time"),
                    "recurring_id": item.get("recurring_id"),
                    "tax2_visible": item.get("tax2_visible"),
                    "warehouse_id": item.get("warehouse_id"),
                    "paid_date": parse_iso_date(item.get("paid_date")),
                    "product_id": item.get("product_id"),
                    "issue_year": item.get("issue_year"),
                    "internal_note": item.get("internal_note"),
                    "invoice_id": item.get("invoice_id"),
                    "invoice_template_id": item.get("invoice_template_id"),
                    "description_long": item.get("description_long"),
                    "description_footer": item.get("description_footer"),
                    "sell_date_kind": item.get("sell_date_kind"),
                    "payment_to_kind": item.get("payment_to_kind"),
                    "exchange_currency": item.get("exchange_currency"),
                    "discount_kind": item.get("discount_kind"),
                    "income": item.get("income"),
                    "from_api": item.get("from_api"),
                    "category_id": item.get("category_id"),
                    "warehouse_document_id": item.get("warehouse_document_id"),
                    "exchange_kind": item.get("exchange_kind"),
                    "exchange_rate": item.get("exchange_rate"),
                    "use_delivery_address": item.get("use_delivery_address"),
                    "delivery_address": item.get("delivery_address"),
                    "accounting_kind": item.get("accounting_kind"),
                    "show_attachments": item.get("show_attachments"),
                    "exchange_currency_rate": item.get("exchange_currency_rate"),
                    "has_attachments": item.get("has_attachments"),
                    "attachments_count": item.get("attachments_count"),
                    "delivery_date": parse_iso_date(item.get("delivery_date")),
                    "fiscal_status": item.get("fiscal_status"),
                    "use_moss": item.get("use_moss"),
                    "transaction_date": parse_iso_date(item.get("transaction_date")),
                    "email_status": item.get("email_status"),
                    "exclude_from_stock_level": item.get("exclude_from_stock_level"),
                    "exclude_from_accounting": item.get("exclude_from_accounting"),
                    "exchange_rate_den": item.get("exchange_rate_den"),
                    "exchange_currency_rate_den": item.get("exchange_currency_rate_den"),
                    "accounting_scheme": item.get("accounting_scheme"),
                    "exchange_difference": item.get("exchange_difference"),
                    "not_cost": item.get("not_cost"),
                    "reverse_charge": item.get("reverse_charge"),
                    "issuer": item.get("issuer"),
                    "use_issuer": item.get("use_issuer"),
                    "cancelled": item.get("cancelled"),

                    # Recipient
                    "recipient_id": item.get("recipient_id"),
                    "recipient_name": item.get("recipient_name"),
                    "recipient_company": item.get("recipient_company"),
                    "recipient_first_name": item.get("recipient_first_name"),
                    "recipient_last_name": item.get("recipient_last_name"),
                    "recipient_tax_no": item.get("recipient_tax_no"),
                    "recipient_street": item.get("recipient_street"),
                    "recipient_post_code": item.get("recipient_post_code"),
                    "recipient_city": item.get("recipient_city"),
                    "recipient_country": item.get("recipient_country"),
                    "recipient_email": item.get("recipient_email"),
                    "recipient_phone": item.get("recipient_phone"),
                    "recipient_note": item.get("recipient_note"),

                    # Other accounting info
                    "accounting_vat_tax_date": parse_iso_date(item.get("accounting_vat_tax_date")),
                    "accounting_income_tax_date": parse_iso_date(item.get("accounting_income_tax_date")),
                    "accounting_other_tax_date": parse_iso_date(item.get("accounting_other_tax_date")),
                    "accounting_status": item.get("accounting_status"),
                    "normalized_number": item.get("normalized_number"),
                    "na_tax_kind": item.get("na_tax_kind"),
                    "issued_to_receipt": item.get("issued_to_receipt"),
                    "gov_id": item.get("gov_id"),
                    "gov_kind": item.get("gov_kind"),
                    "gov_status": item.get("gov_status"),
                    "sales_code": item.get("sales_code"),
                    "additional_invoice_field": item.get("additional_invoice_field"),
                    "products_margin": item.get("products_margin"),
                    "payment_url": item.get("payment_url"),
                    "view_url": item.get("view_url"),
                    "invoice_for_receipt_id": item.get("invoice_for_receipt_id"),
                    "receipt_for_invoice_id": item.get("receipt_for_invoice_id"),

                    # Flags
                    "overdue": item.get("overdue?"),
                    "get_tax_name": item.get("get_tax_name"),
                    "tax_visible": item.get("tax_visible?"),
                    "tax_name_type": item.get("tax_name_type"),
                    "split_payment": item.get("split_payment"),

                    # JSON fields
                    "gtu_codes": item.get("gtu_codes"),
                    "procedure_designations": item.get("procedure_designations"),
                    "calculating_strategy": item.get("calculating_strategy"),
                }
            )
            total_invoices += 1

        print(f"Successfully fetched {total_invoices} invoices...")
        page += 1

    print(f"Total invoices fetched: {total_invoices}")

def fetch_invoice_by_id(invoice_id, base_url, api_token):
    url = f"{base_url}/invoices/{invoice_id}.json?api_token={api_token}"
    response = requests.get(url)

    if response.status_code != 200:
        raise Exception(f"Failed to fetch invoice {invoice_id}: {response.status_code}")

    data = response.json()
    fakturownia_invoice = FakturowniaInvoice.objects.get(id=invoice_id)

    # Kiểm tra updated_at nếu đã tồn tại thông tin rồi
    updated_str = data.get("updated_at")
    if updated_str:
        updated_api = parse_datetime(updated_str) if "T" in updated_str else parse_date(updated_str)
        existing_info = FakturowniaInvoiceInformation.objects.filter(id=invoice_id).first()
        if existing_info and existing_info.updated_at == updated_api:
            print(f"⏩ Skipping invoice {invoice_id} (no change)")
            return  # Không cần update

    # Nếu khác thì tiếp tục update như cũ
    invoice_info_data = {
        key: value
        for key, value in data.items()
        if key in [f.name for f in FakturowniaInvoiceInformation._meta.fields]
    }

    date_fields = [
        "sell_date", "payment_to", "issue_date", "paid_date",
        "created_at", "updated_at", "sent_time", "print_time",
        "delivery_date", "transaction_date",
        "accounting_vat_tax_date", "accounting_income_tax_date", "accounting_other_tax_date"
    ]
    for field in date_fields:
        if field in invoice_info_data:
            value = invoice_info_data[field]
            if isinstance(value, str) and value.strip():
                invoice_info_data[field] = parse_datetime(value) if 'T' in value else parse_date(value)
            else:
                invoice_info_data[field] = None

    invoice_info_data['fakturownia_invoice'] = fakturownia_invoice

    invoice_info, _ = FakturowniaInvoiceInformation.objects.update_or_create(
        id=invoice_id,
        defaults=invoice_info_data
    )

    # Delete old positions
    FakturowniaInvoicePosition.objects.filter(invoice=invoice_info).delete()

    for pos in data.get("positions", []):
        pos_data = {
            key: value
            for key, value in pos.items()
            if key in [f.name for f in FakturowniaInvoicePosition._meta.fields]
        }

        for field in ["created_at", "updated_at"]:
            if field in pos_data:
                value = pos_data[field]
                if value:
                    pos_data[field] = parse_datetime(value)

        pos_data['invoice'] = invoice_info
        FakturowniaInvoicePosition.objects.create(**pos_data)

    print(f"✅ Updated invoice {invoice_id}")
    return invoice_info

def do_fetch_fakturownia_invoice_positions(invoice_id=None):
    vendor_config = VendorConfig.objects.get(vendor="fakturownia")
    api_token = vendor_config.api_key
    base_url = vendor_config.base_url

    if invoice_id:
        # Cập nhật 1 hóa đơn
        fetch_invoice_by_id(invoice_id, base_url, api_token)
    else:
        # Cập nhật toàn bộ hóa đơn đã tồn tại
        invoice_ids = FakturowniaInvoice.objects.values_list("id", flat=True)
        for inv_id in invoice_ids:
            try:
                fetch_invoice_by_id(inv_id, base_url, api_token)
                print(f"✅ Updated invoice {inv_id}")
            except Exception as e:
                print(f"❌ Failed to update invoice {inv_id}: {e}")    
                
def do_fetch_fakturownia_products(page=1):
    vendor_config = VendorConfig.objects.get(vendor="fakturownia")
    base_url = vendor_config.base_url
    api_token = vendor_config.api_key
    
    per_page = 100
    total_products = 0

    while True:
        url = f"{base_url}/products.json?page={page}&per_page={per_page}&api_token={api_token}"
        response = requests.get(url)

        if response.status_code != 200:
            print(f"Error Fetching API Fakturownia: {response.status_code}")
            return JsonResponse({"error": f"Failed to fetch products. Status code: {response.status_code}"}, status=500)

        products = response.json()
        if not products:
            break  # Nếu không còn dữ liệu, thoát vòng lặp

        for item in products:
            FakturowniaProduct.objects.update_or_create(
                id=item["id"],
                defaults={
                    "name": item["name"],
                    "description": item["description"],
                    "price_net": safe_decimal(item["price_net"]),
                    "tax": safe_decimal(item["tax"]),
                    "created_at": item["created_at"],
                    "updated_at": item["updated_at"],
                    "automatic_sales": item["automatic_sales"],
                    "limited": item["limited"],
                    "warehouse_quantity": safe_decimal(item["warehouse_quantity"]),
                    "available_from": item["available_from"],
                    "available_to": item["available_to"],
                    "payment_callback": item["payment_callback"],
                    "payment_url_ok": item["payment_url_ok"],
                    "payment_url_error": item["payment_url_error"],
                    "token": item["token"],
                    "quantity": item["quantity"],
                    "quantity_unit": item["quantity_unit"],
                    "disabled": item["disabled"],
                    "price_gross": safe_decimal(item["price_gross"]),
                    "price_tax": safe_decimal(item["price_tax"]),
                    "form_fields_horizontal": item["form_fields_horizontal"],
                    "form_fields": item["form_fields"],
                    "form_name": item["form_name"],
                    "form_description": item["form_description"],
                    "quantity_sold_outside": safe_decimal(item["quantity_sold_outside"]),
                    "form_kind": item["form_kind"],
                    "form_template": item["form_template"],
                    "elastic_price": item["elastic_price"],
                    "next_product_id": safe_int(item["next_product_id"]),
                    "quantity_sold_in_invoices": safe_decimal(item["quantity_sold_in_invoices"]),
                    "deleted": item["deleted"],
                    "code": item["code"],
                    "currency": item["currency"],
                    "ecommerce": item["ecommerce"],
                    "period": item["period"],
                    "show_elastic_price": item["show_elastic_price"],
                    "elastic_price_details": item["elastic_price_details"],
                    "elastic_price_date_trigger": item["elastic_price_date_trigger"],
                    "iid": item["iid"],
                    "purchase_price_net": safe_decimal(item["purchase_price_net"]),
                    "purchase_price_gross": safe_decimal(item["purchase_price_gross"]),
                    "use_formula": item["use_formula"],
                    "formula": item["formula"],
                    "formula_test_field": item["formula_test_field"],
                    "stock_level": safe_decimal(item["stock_level"]),
                    "sync": item["sync"],
                    "category_id": safe_int(item["category_id"]),
                    "kind": item["kind"],
                    "package": item["package"],
                    "package_product_ids": item["package_product_ids"],
                    "department_id": safe_int(item["department_id"]),
                    "use_product_warehouses": item["use_product_warehouses"],
                    "purchase_price_tax": safe_decimal(item["purchase_price_tax"]),
                    "purchase_tax": safe_decimal(item["purchase_tax"]),
                    "service": item["service"],
                    "use_quantity_discount": item["use_quantity_discount"],
                    "quantity_discount_details": item["quantity_discount_details"],
                    "price_net_on_payment": item["price_net_on_payment"],
                    "warehouse_numbers_updated_at": item["warehouse_numbers_updated_at"],
                    "ean_code": item["ean_code"],
                    "weight": safe_decimal(item["weight"]),
                    "weight_unit": item["weight_unit"],
                    "size_height": safe_decimal(item["size_height"]),
                    "size_width": safe_decimal(item["size_width"]),
                    "size": safe_decimal(item["size"]),
                    "size_unit": item["size_unit"],
                    "auto_payment_department_id": safe_int(item["auto_payment_department_id"]),
                    "attachments_count": safe_int(item["attachments_count"]),
                    "image_url": item["image_url"],
                    "tax2": safe_decimal(item["tax2"]),
                    "purchase_tax2": safe_decimal(item["purchase_tax2"]),
                    "supplier_code": item["supplier_code"],
                    "package_products_details": item["package_products_details"],
                    "siteor_disabled": item["siteor_disabled"],
                    "use_moss": item["use_moss"],
                    "subscription_id": safe_int(item["subscription_id"]),
                    "accounting_id": safe_int(item["accounting_id"]),
                    "status": item["status"],
                    "restricted_to_warehouses": item["restricted_to_warehouses"],
                    "gtu_codes": item["gtu_codes"],
                    "tag_list": item["tag_list"],
                    "gtu_code": item["gtu_code"],
                    "electronic_service": item["electronic_service"],
                    "is_delivery": item["is_delivery"],
                }
            )
            total_products += 1

        print(f"Successfully fetched {total_products} products...")  # Debug log
        page += 1  # Chuyển sang trang tiếp theo

    print(f"Total products fetched: {total_products}")

def do_fetch_fakturownia_clients():
    vendor_config = VendorConfig.objects.get(vendor="fakturownia")
    base_url = vendor_config.base_url
    api_token = vendor_config.api_key

    page = 1
    per_page = 25
    total_client = 0

    while True:
        url = f"{base_url}/clients.json/?page={page}&per_page={per_page}&api_token={api_token}"
        response = requests.get(url)

        if response.status_code != 200:
            print(f"❌ Error Fetching Fakturownia Clients: {response.status_code}")
            break

        clients = response.json()
        if not clients:
            break

        for item in clients:
            FakturowniaClient.objects.update_or_create(
                id=item["id"],
                defaults={
                    "name": item.get("name"),
                    "tax_no": item.get("tax_no"),
                    "post_code": item.get("post_code"),
                    "city": item.get("city"),
                    "street": item.get("street"),
                    "first_name": item.get("first_name"),
                    "country": item.get("country"),
                    "email": item.get("email"),
                    "phone": item.get("phone"),
                    "www": item.get("www"),
                    "fax": item.get("fax"),
                    "created_at": item.get("created_at"),
                    "updated_at": item.get("updated_at"),
                    "street_no": item.get("street_no"),
                    "kind": item.get("kind"),
                    "bank": item.get("bank"),
                    "bank_account": item.get("bank_account"),
                    "bank_account_id": item.get("bank_account_id"),
                    "shortcut": item.get("shortcut"),
                    "note": item.get("note"),
                    "last_name": item.get("last_name"),
                    "referrer": item.get("referrer"),
                    "token": item.get("token"),
                    "fuid": item.get("fuid"),
                    "fname": item.get("fname"),
                    "femail": item.get("femail"),
                    "department_id": item.get("department_id"),
                    "import_id": item.get("import_id"),
                    "discount": item.get("discount"),
                    "payment_to_kind": item.get("payment_to_kind"),
                    "category_id": item.get("category_id"),
                    "use_delivery_address": item.get("use_delivery_address"),
                    "delivery_address": item.get("delivery_address"),
                    "person": item.get("person"),
                    "panel_user_id": item.get("panel_user_id"),
                    "use_mass_payment": item.get("use_mass_payment"),
                    "external_id": item.get("external_id"),
                    "company": item.get("company"),
                    "title": item.get("title"),
                    "mobile_phone": item.get("mobile_phone"),
                    "register_number": item.get("register_number"),
                    "tax_no_check": item.get("tax_no_check"),
                    "attachments_count": item.get("attachments_count"),
                    "default_payment_type": item.get("default_payment_type"),
                    "buyer_id": item.get("buyer_id"),
                    "price_list_id": item.get("price_list_id"),
                    "panel_url": item.get("panel_url"),
                }
            )
            total_client += 1

        print(f"✅ Fetched {total_client} clients so far...")
        page += 1

    print(f"🎉 Total clients fetched: {total_client}")
    
def do_fetch_fakturownia_warehouse():
    """
    Fetch warehouse list from Fakturownia API and save/update to database.
    """
    vendor_config = VendorConfig.objects.get(vendor="fakturownia")
    base_url = vendor_config.base_url
    api_token = vendor_config.api_key
    
    url = f"{base_url}/warehouses.json?api_token={api_token}"
    response = requests.get(url)

    if response.status_code != 200:
        print(f"Error Fetching API Fakturownia: {response.status_code}")
        return JsonResponse({"error": f"Failed to fetch warehouses. Status code: {response.status_code}"}, status=500)

    warehouses = response.json()
    total_warehouse = 0

    for item in warehouses:
        FakturowniaWarehouse.objects.update_or_create(
            id=item["id"],  # ID là primary key
            defaults={
                "name": item["name"],
                "description": item.get("description", ""),
                "account_id": item.get("account_id"),
                "updater_id": item.get("updater_id"),
                "creator_id": item.get("creator_id"),
                "kind": item.get("kind", ""),
                "created_at": item.get("created_at"),
                "updated_at": item.get("updated_at"),
                "deleted": item.get("deleted", False),
                "active": item.get("active", True),
                "use_product_warehouse_cache": item.get("use_product_warehouse_cache", False),
                "siteor_shop_id": item.get("siteor_shop_id"),
            }
        )
        total_warehouse += 1

    print(f"Total warehouses fetched: {total_warehouse}")
    
def do_fetch_fakturownia_warehouse_documents(page=1):
    vendor_config = VendorConfig.objects.get(vendor="fakturownia")
    base_url = vendor_config.base_url
    api_token = vendor_config.api_key
    
    per_page = 100  # Số lượng sản phẩm mỗi lần gọi API
    total_warehouse_documents = 0
    
    while True:
        url = f"{base_url}/warehouse_documents.json?page={page}&per_page={per_page}&api_token={api_token}"
        response = requests.get(url)
        
        if response.status_code != 200:
            print(f"Error Fetching API Fakturownia: {response.status_code}")
            return JsonResponse({"error": f"Failed to fetch products. Status code: {response.status_code}"}, status=500)
        
        warehouse_documents = response.json()
        if not warehouse_documents:
            break
        
        for item in warehouse_documents:
            FakturowniaWarehouseDocument.objects.update_or_create(
                id=item["id"],
                defaults={
                    "kind": item.get("kind"),
                    "supplier": item.get("supplier") or None,  # Fix lỗi
                    "recipient": item.get("recipient") or None,  # Fix lỗi
                    "description": item.get("description"),
                    "issue_date": item.get("issue_date"),
                    "number": item.get("number"),
                    "warehouse_id": item.get("warehouse_id") or None,  # Fix lỗi
                    "updater_id": item.get("updater_id") or None,
                    "creator_id": item.get("creator_id") or None,
                    "deleted": item.get("deleted"),
                    "created_at": item.get("created_at"),
                    "updated_at": item.get("updated_at"),
                    "pattern": item.get("pattern"),
                    "pattern_nr": item.get("pattern_nr") or None,
                    "pattern_nr_m": item.get("pattern_nr_m") or None,
                    "pattern_nr_d": item.get("pattern_nr_d") or None,
                    "issue_year": item.get("issue_year") or None,
                    "external_id": item.get("external_id"),
                    "exchange_rate": item.get("exchange_rate") or None,
                    "currency": item.get("currency"),
                    "oid": item.get("oid"),
                    "client_id": item.get("client_id") or None,
                    "expected_delivery_date": parse_iso_date(item.get("expected_delivery_date")),
                    "recipient_ref": item.get("recipient_ref"),
                    "warehouse_document_id": item.get("warehouse_document_id") or None,
                    "seller_person": item.get("seller_person"),
                    "buyer_person": item.get("buyer_person"),
                    "gave_person": item.get("gave_person"),
                    "department_id": item.get("department_id") or None,
                    "lang": item.get("lang"),
                    "department_name": item.get("department_name"),
                    "department_tax_no_kind": item.get("department_tax_no_kind"),
                    "department_tax_no": item.get("department_tax_no"),
                    "department_bank_account": item.get("department_bank_account"),
                    "client_company": item.get("client_company"),
                    "client_title": item.get("client_title"),
                    "client_first_name": item.get("client_first_name"),
                    "client_last_name": item.get("client_last_name"),
                    "client_name": item.get("client_name"),
                    "client_tax_no_kind": item.get("client_tax_no_kind"),
                    "client_tax_no": item.get("client_tax_no"),
                    "client_street": item.get("client_street"),
                    "client_post_code": item.get("client_post_code"),
                    "client_city": item.get("client_city"),
                    "client_bank_account": item.get("client_bank_account"),
                    "client_bank": item.get("client_bank"),
                    "client_country": item.get("client_country"),
                    "client_note": item.get("client_note"),
                    "client_email": item.get("client_email"),
                    "client_phone": item.get("client_phone"),
                    "client_delivery_address": item.get("client_delivery_address"),
                    "client_use_delivery_address": item.get("client_use_delivery_address"),
                    "exchange_currency": item.get("exchange_currency"),
                    "exchange_kind": item.get("exchange_kind"),
                    "exchange_currency_rate": item.get("exchange_currency_rate") or None,
                    "exchange_date": item.get("exchange_date"),
                    "exchange_note": item.get("exchange_note"),
                    "price_net": item.get("price_net") or None,
                    "price_gross": item.get("price_gross") or None,
                    "price_tax": item.get("price_tax") or None,
                    "calculating_strategy": item.get("calculating_strategy"),
                }
            )

            total_warehouse_documents += 1 
            
        print(f"Successfully fetched {total_warehouse_documents} warehouse documents...")
        page += 1
        
    print(f"Total warehouse documents fetched: {total_warehouse_documents}")
    
def do_fetch_all_fakturownia_warehouse_actions():
    vendor_config = VendorConfig.objects.get(vendor="fakturownia")
    base_url = vendor_config.base_url
    api_token = vendor_config.api_key
    
    warehouse_documents = FakturowniaWarehouseDocument.objects.all().values_list('id', flat=True)
    total_actions = 0
    errors = []

    for warehouse_document_id in warehouse_documents:
        url = f"{base_url}/warehouse_documents/{warehouse_document_id}.json?api_token={api_token}"
        response = requests.get(url)

        if response.status_code != 200:
            error_message = f"Failed to fetch warehouse_document_id {warehouse_document_id}. Status code: {response.status_code}"
            print(error_message)
            errors.append(error_message)
            continue

        data = response.json()
        actions = data.get("warehouse_actions", [])

        if not actions:
            print(f"No warehouse actions found for Document {data['id']}")
            continue

        for action in actions:
            product_id = action.get("product_id")

            # Kiểm tra product_id có tồn tại hay không
            if not product_id or not FakturowniaProduct.objects.filter(id=product_id).exists():
                print(f"Product {product_id} not found for Action {action['id']} in Document {data['id']}, skipping.")
                continue

            # Nếu qua kiểm tra thì mới insert/update
            FakturowniaWarehouseAction.objects.update_or_create(
                id=action["id"],
                defaults={
                    "kind": action.get("kind"),
                    "description": action.get("description"),
                    "warehouse_document_id": action.get("warehouse_document_id"),
                    "product_id": product_id,
                    "warehouse_id": action.get("warehouse_id"),
                    "warehouse2_id": action.get("warehouse2_id"),
                    "quantity": safe_decimal(action.get("quantity")),
                    "quantity_unit": action.get("quantity_unit"),
                    "price_net": safe_decimal(action.get("price_net")),
                    "price_gross": safe_decimal(action.get("price_gross")),
                    "price_tax": safe_decimal(action.get("price_tax")),
                    "total_price_net": safe_decimal(action.get("total_price_net")),
                    "total_price_gross": safe_decimal(action.get("total_price_gross")),
                    "total_price_tax": safe_decimal(action.get("total_price_tax")),
                    "tax": safe_decimal(action.get("tax")),
                    "purchase_price_net": safe_decimal(action.get("purchase_price_net")),
                    "purchase_price_gross": safe_decimal(action.get("purchase_price_gross")),
                    "sign": action.get("sign"),
                    "product_name": action.get("product_name"),
                    "currency": action.get("currency"),
                    "left_quantity": safe_decimal(action.get("left_quantity")),
                    "created_at": action.get("created_at"),
                    "updated_at": action.get("updated_at"),
                    "deleted": action.get("deleted", False),
                }
            )
            total_actions += 1
            
        print(f"Updated Action {action['id']} from Document {data['id']}")

    print(f"Total warehouse document actions fetched and updated: {total_actions}")

@transaction.atomic
def do_fetch_fakturownia_doc_and_actions_by_id(doc_id: int) -> dict:
    vendor = VendorConfig.objects.get(vendor="fakturownia")
    base_url = vendor.base_url.rstrip("/")
    api_token = vendor.api_key

    url = f"{base_url}/warehouse_documents/{doc_id}.json?api_token={api_token}"
    resp = requests.get(url)
    if resp.status_code == 404:
        raise ValueError(f"Document {doc_id} not found on Fakturownia (404).")
    if resp.status_code != 200:
        raise RuntimeError(f"Fakturownia returned code {resp.status_code} for document {doc_id}.")

    data = resp.json()

    # 1) Upsert Document
    doc_defaults = {
        "kind": data.get("kind"),
        "supplier": data.get("supplier") or None,
        "recipient": data.get("recipient") or None,
        "description": data.get("description"),
        "issue_date": data.get("issue_date"),
        "number": data.get("number"),
        "warehouse_id": data.get("warehouse_id") or None,
        "updater_id": data.get("updater_id") or None,
        "creator_id": data.get("creator_id") or None,
        "deleted": data.get("deleted", False),
        "created_at": data.get("created_at"),
        "updated_at": data.get("updated_at"),
        "pattern": data.get("pattern"),
        "pattern_nr": data.get("pattern_nr") or None,
        "pattern_nr_m": data.get("pattern_nr_m") or None,
        "pattern_nr_d": data.get("pattern_nr_d") or None,
        "issue_year": data.get("issue_year") or None,
        "external_id": data.get("external_id"),
        "exchange_rate": safe_decimal(data.get("exchange_rate")),
        "currency": data.get("currency"),
        "oid": data.get("oid"),
        "client_id": data.get("client_id") or None,
        "expected_delivery_date": parse_iso_date(data.get("expected_delivery_date")),
        "recipient_ref": data.get("recipient_ref"),
        "warehouse_document_id": data.get("warehouse_document_id") or None,
        "seller_person": data.get("seller_person"),
        "buyer_person": data.get("buyer_person"),
        "gave_person": data.get("gave_person"),
        "department_id": data.get("department_id") or None,
        "lang": data.get("lang"),
        "department_name": data.get("department_name"),
        "department_tax_no_kind": data.get("department_tax_no_kind"),
        "department_tax_no": data.get("department_tax_no"),
        "department_bank_account": data.get("department_bank_account"),
        "client_company": data.get("client_company", False),
        "client_title": data.get("client_title"),
        "client_first_name": data.get("client_first_name"),
        "client_last_name": data.get("client_last_name"),
        "client_name": data.get("client_name"),
        "client_tax_no_kind": data.get("client_tax_no_kind"),
        "client_tax_no": data.get("client_tax_no"),
        "client_street": data.get("client_street"),
        "client_post_code": data.get("client_post_code"),
        "client_city": data.get("client_city"),
        "client_bank_account": data.get("client_bank_account"),
        "client_bank": data.get("client_bank"),
        "client_country": data.get("client_country"),
        "client_note": data.get("client_note"),
        "client_email": data.get("client_email"),
        "client_phone": data.get("client_phone"),
        "client_delivery_address": data.get("client_delivery_address"),
        "client_use_delivery_address": data.get("client_use_delivery_address", False),
        "exchange_currency": data.get("exchange_currency"),
        "exchange_kind": data.get("exchange_kind"),
        "exchange_currency_rate": safe_decimal(data.get("exchange_currency_rate")),
        "exchange_date": data.get("exchange_date"),
        "exchange_note": data.get("exchange_note"),
        "price_net": safe_decimal(data.get("price_net")),
        "price_gross": safe_decimal(data.get("price_gross")),
        "price_tax": safe_decimal(data.get("price_tax")),
        "calculating_strategy": data.get("calculating_strategy"),
    }

    doc_obj, _created = FakturowniaWarehouseDocument.objects.update_or_create(
        id=data["id"], defaults=doc_defaults
    )

    # 2) Upsert Actions (nếu API trả)
    actions = data.get("warehouse_actions", []) or []
    upserted_actions = 0
    skipped_actions = 0

    for act in actions:
        product_id = act.get("product_id")
        # Bảo thủ: chỉ upsert action nếu product đã tồn tại trong DB (giống logic hiện tại của bạn)
        if not product_id or not FakturowniaProduct.objects.filter(id=product_id).exists():
            skipped_actions += 1
            continue

        FakturowniaWarehouseAction.objects.update_or_create(
            id=act["id"],
            defaults={
                "kind": act.get("kind"),
                "description": act.get("description"),
                "warehouse_document_id": act.get("warehouse_document_id"),
                "product_id": product_id,
                "warehouse_id": act.get("warehouse_id"),
                "warehouse2_id": act.get("warehouse2_id"),
                "quantity": safe_decimal(act.get("quantity")),
                "quantity_unit": act.get("quantity_unit"),
                "price_net": safe_decimal(act.get("price_net")),
                "price_gross": safe_decimal(act.get("price_gross")),
                "price_tax": safe_decimal(act.get("price_tax")),
                "total_price_net": safe_decimal(act.get("total_price_net")),
                "total_price_gross": safe_decimal(act.get("total_price_gross")),
                "total_price_tax": safe_decimal(act.get("total_price_tax")),
                "tax": safe_decimal(act.get("tax")),
                "purchase_price_net": safe_decimal(act.get("purchase_price_net")),
                "purchase_price_gross": safe_decimal(act.get("purchase_price_gross")),
                "sign": act.get("sign"),
                "product_name": act.get("product_name"),
                "currency": act.get("currency"),
                "left_quantity": safe_decimal(act.get("left_quantity")),
                "created_at": act.get("created_at"),
                "updated_at": act.get("updated_at"),
                "deleted": act.get("deleted", False),
            },
        )
        upserted_actions += 1

    return {
        "document_id": doc_obj.id,
        "actions_upserted": upserted_actions,
        "actions_skipped": skipped_actions,
    }

def do_fetch_fakturownia_departments():
    vendor_config = VendorConfig.objects.get(vendor="fakturownia")
    base_url = vendor_config.base_url
    api_token = vendor_config.api_key

    url = f"{base_url}/departments.json?api_token={api_token}"
    response = requests.get(url)

    if response.status_code != 200:
        print(f"❌ Error fetching departments: {response.status_code}")
        return

    departments = response.json()
    print(f"📦 Found {len(departments)} departments")

    for item in departments:
        try:
            department_id = item["id"]
            data = dict(item)  # Copy toàn bộ fields
            data.pop("id", None)

            # Lấy và tách additional_fields nếu có
            raw_additional_fields = data.pop("additional_fields", {})
            additional_field_names = [
                "bdo_no", "default_exempt_tax_kind", "wd_pattern_pzk", "wd_pattern_wzk",
                "wd_pattern_rw", "wd_pattern_pw", "warehouse_document_email_subject",
                "warehouse_document_email_template_kind", "warehouse_document_email_template",
                "overdue_print_text_kind", "formal_letter_print_text_kind",
            ]
            additional_fields_data = {
                field: raw_additional_fields.get(field)
                for field in additional_field_names
                if field in raw_additional_fields
            }

            # Parse datetime fields nếu có
            datetime_fields = [
                "created_at", "updated_at", "logo_updated_at",
                "stamp_updated_at", "sec_stamp_updated_at"
            ]
            for dt_field in datetime_fields:
                if data.get(dt_field):
                    data[dt_field] = (
                        parse_datetime(data[dt_field])
                        if "T" in data[dt_field]
                        else parse_date(data[dt_field])
                    )

            # Tạo hoặc cập nhật Department
            department_obj, created = FakturowniaDepartment.objects.update_or_create(
                id=department_id,
                defaults=data
            )

            # Tạo hoặc cập nhật bảng phụ nếu có dữ liệu
            if any(v for v in additional_fields_data.values()):
                FakturowniaDepartmentAdditional.objects.update_or_create(
                    fakturownia_department=department_obj,
                    defaults=additional_fields_data
                )

            print(f"{'🆕 Created' if created else '🔄 Updated'} department: {department_id} - {department_obj.name}")

        except Exception as e:
            print(f"❌ Error processing department {item.get('id')}: {e}")
