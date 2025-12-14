from api.models import (DotykackaOrder, DotykackaOrderItem, DotykackaProduct, DotykackaCategory, DotykackaProductIngredient, DotykackaWarehouse)
from api.views.dotykacka_view import (
    fetch_and_update_auto,
    fetch_and_update_by_date,
    process_orders, 
    process_order_items, 
    process_product_item, 
    process_category_item, 
    process_product_ingredient_item, 
    process_warehouse_item, 
    get_access_token, 
    sync_warehouse_products
)
from django.test import RequestFactory

def do_update_dotykacka_orders():
    return fetch_and_update_by_date(RequestFactory().get("/?full=true"), "orders", DotykackaOrder, process_orders)

def do_update_dotykacka_order_items():
    return fetch_and_update_by_date(RequestFactory().get("/?full=true"), "order-items", DotykackaOrderItem, process_order_items)

def do_update_dotykacka_products():
    return fetch_and_update_auto(RequestFactory().get("/?full=true"), "products", DotykackaProduct, process_product_item)

def do_update_dotykacka_categories():
    return fetch_and_update_auto(RequestFactory().get("/?full=true"), "categories", DotykackaCategory, process_category_item)

def do_update_dotykacka_products_ingredients():
    return fetch_and_update_auto(RequestFactory().get("/?full=true"), "product-ingredients", DotykackaProductIngredient, process_product_ingredient_item)

def do_update_dotykacka_warehouses():
    return fetch_and_update_auto(RequestFactory().get("/?full=true"), "warehouses", DotykackaWarehouse, process_warehouse_item)

def do_update_dotykacka_warehouse_products(warehouse_id):
    access_token, cloud_id, _ = get_access_token(force_refresh=True)
    return sync_warehouse_products(cloud_id, warehouse_id, access_token)
