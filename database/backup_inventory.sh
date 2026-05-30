#!/usr/bin/env bash
# Database Backup Script for Linux/macOS

DB_NAME="inventory_management"
DB_USER="root"
DB_PASSWORD="your_password"
BACKUP_DIR="$(cd "$(dirname "$0")" && pwd)/backups"

mkdir -p "$BACKUP_DIR"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
OUTPUT_FILE="$BACKUP_DIR/${DB_NAME}_${TIMESTAMP}.sql"

mysqldump -u"$DB_USER" -p"$DB_PASSWORD" --single-transaction --routines --triggers "$DB_NAME" > "$OUTPUT_FILE"
echo "Backup completed: $OUTPUT_FILE"
