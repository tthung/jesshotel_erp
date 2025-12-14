#!/bin/bash

PROJECT_DIR="/root/jesshotel_erp"
VENV_DIR="$PROJECT_DIR/venv"
PYTHON="$VENV_DIR/bin/python"
MANAGE="$PROJECT_DIR/manage.py"

LOGFILE="$PROJECT_DIR/logs/cronjob_update.log"
mkdir -p "$(dirname "$LOGFILE")"

echo "=== Cronjob Started at $(date) ===" >> $LOGFILE

declare -a COMMANDS=(
    "$PYTHON $MANAGE cronjob_update_dotykacka_data --type=orders"
    "$PYTHON $MANAGE cronjob_update_dotykacka_data --type=order-items"
    "$PYTHON $MANAGE cronjob_update_dotykacka_data --type=product"
    "$PYTHON $MANAGE cronjob_update_dotykacka_data --type=category"
    "$PYTHON $MANAGE cronjob_update_dotykacka_data --type=product-ingredients"
    "$PYTHON $MANAGE cronjob_update_dotykacka_data --type=warehouse"
    "$PYTHON $MANAGE cronjob_update_dotykacka_data --type=warehouse-products"
    "$PYTHON $MANAGE cronjob_update_fakturownia_data --type=clients"
    "$PYTHON $MANAGE cronjob_update_fakturownia_data --type=invoices"
    "$PYTHON $MANAGE cronjob_update_fakturownia_data --type=products"
    "$PYTHON $MANAGE cronjob_update_fakturownia_data --type=warehouse"
    "$PYTHON $MANAGE cronjob_update_fakturownia_data --type=warehouse-documents"
    "$PYTHON $MANAGE cronjob_update_fakturownia_data --type=warehouse-actions"
    "$PYTHON $MANAGE cronjob_update_fakturownia_data --type=invoice-positions"
)

for i in "${!COMMANDS[@]}"; do
    (
        sleep $((i * 600))
        echo "[$(date)] Running: ${COMMANDS[$i]}" >> $LOGFILE
        ${COMMANDS[$i]} >> $LOGFILE 2>&1
    ) &
done

wait
echo "=== Cronjob Finished at $(date) ===" >> $LOGFILE