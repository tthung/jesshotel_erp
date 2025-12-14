from django.core.management.base import BaseCommand
from api.models import DotykackaWarehouse
from api.utils.dotykacka_logic_fetch import (
    do_update_dotykacka_orders, 
    do_update_dotykacka_order_items, 
    do_update_dotykacka_products, 
    do_update_dotykacka_categories, 
    do_update_dotykacka_products_ingredients, 
    do_update_dotykacka_warehouses, 
    do_update_dotykacka_warehouse_products)

VALID_TYPES = [ "orders" , "order-items", "product", "category", "product-ingredients", "warehouse", "warehouse-products", "all"]

class Command(BaseCommand):
    help = "Update Dotykacka data (product, category, warehouse). Use --type option."

    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            type=str,
            default='all',
            help="Type of data to update: orders | order-items | product | category | product-ingredients | warehouse | warehouse-products | all"
        )
        parser.add_argument(
            '--warehouse-id',
            type=str,
            default=None,
            help="Warehouse ID for updating warehouse-products"
        )

    def handle(self, *args, **options):
        data_type = options['type']
        warehouse_id_option = options.get('warehouse_id')

        if data_type not in VALID_TYPES:
            print(f"❌ Invalid type: {data_type}. Must be one of {VALID_TYPES}")
            return

        if data_type in ['orders', 'all']:
            print("⏳ Updating orders...")
            do_update_dotykacka_orders()

        if data_type in ['order-items', 'all']:
            print("⏳ Updating order items...")
            do_update_dotykacka_order_items()

        if data_type in ['product', 'all']:
            print("⏳ Updating products...")
            do_update_dotykacka_products()

        if data_type in ['category', 'all']:
            print("⏳ Updating categories...")
            do_update_dotykacka_categories()

        if data_type in ['product-ingredients', 'all']:
            print("⏳ Updating product ingredients...")
            do_update_dotykacka_products_ingredients()

        if data_type in ['warehouse', 'all']:
            print("⏳ Updating warehouses...")
            do_update_dotykacka_warehouses()

        if data_type == 'warehouse-products':
            print("⏳ Updating all warehouse products for each warehouse...")
            if warehouse_id_option:
                # Tách danh sách warehouse ID
                warehouse_id_list = [wid.strip() for wid in warehouse_id_option.split(",")]
                warehouse_ids = DotykackaWarehouse.objects.filter(warehouse_id__in=warehouse_id_list) \
                                                        .values_list('warehouse_id', flat=True)
            else:
                warehouse_ids = DotykackaWarehouse.objects.values_list('warehouse_id', flat=True)

            for wid in warehouse_ids:
                print(f"➡️  Warehouse ID: {wid}")
                do_update_dotykacka_warehouse_products(wid)

        print("✅ Done updating Dotykacka data.")
