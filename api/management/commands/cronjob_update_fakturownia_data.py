from django.core.management.base import BaseCommand
from api.utils.fakturownia_logic_fetch import do_fetch_fakturownia_clients, do_fetch_fakturownia_invoices, do_fetch_fakturownia_products, do_fetch_fakturownia_warehouse, do_fetch_fakturownia_warehouse_documents, do_fetch_all_fakturownia_warehouse_actions, do_fetch_fakturownia_invoice_positions


VALID_TYPES = [
    "clients", "invoices", "invoice-positions",
    "products", "warehouse", "warehouse-documents", "warehouse-actions", "all"
]

class Command(BaseCommand):
    help = "Update Fakturownia data. Use --type option."

    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            type=str,
            default='all',
            help="Type of data to update: clients | invoices | invoice-positions | products | warehouse | warehouse-documents | warehouse-actions | all"
        )

    def handle(self, *args, **options):
        data_type = options['type']
        if data_type not in VALID_TYPES:
            self.stderr.write(f"❌ Invalid type: {data_type}. Must be one of {VALID_TYPES}")
            return

        if data_type in ['clients', 'all']:
            self.stdout.write("⏳ Updating clients...")
            do_fetch_fakturownia_clients()

        if data_type in ['invoices', 'all']:
            self.stdout.write("⏳ Updating invoices...")
            do_fetch_fakturownia_invoices()

        if data_type in ['invoice-positions', 'all']:
            self.stdout.write("⏳ Updating invoice positions...")
            do_fetch_fakturownia_invoice_positions()

        if data_type in ['products', 'all']:
            self.stdout.write("⏳ Updating products...")
            do_fetch_fakturownia_products()

        if data_type in ['warehouse', 'all']:
            self.stdout.write("⏳ Updating warehouses...")
            do_fetch_fakturownia_warehouse()

        if data_type in ['warehouse-documents', 'all']:
            self.stdout.write("⏳ Updating warehouse documents...")
            do_fetch_fakturownia_warehouse_documents()

        if data_type in ['warehouse-actions', 'all']:
            self.stdout.write("⏳ Updating warehouse actions...")
            do_fetch_all_fakturownia_warehouse_actions()

        self.stdout.write("✅ Done updating Fakturownia data.")
