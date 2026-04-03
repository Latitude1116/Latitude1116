#!/bin/bash
# Installs a daily cron job that runs stock_alert.py at 09:00 local time.
# Run this once on the machine where you want the alerts to fire.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="$(which python3)"
LOG="$SCRIPT_DIR/stock_alert.log"

CRON_LINE="0 9 * * * $PYTHON $SCRIPT_DIR/stock_alert.py >> $LOG 2>&1"

# Remove any old entry for this script, then add the new one
( crontab -l 2>/dev/null | grep -v "stock_alert.py"; echo "$CRON_LINE" ) | crontab -

echo "Cron job installed:"
crontab -l | grep stock_alert
echo ""
echo "The job will run daily at 09:00."
echo "Logs: $LOG"
echo ""
echo "Before first run, copy .env.example to .env and fill in your credentials:"
echo "  cp $SCRIPT_DIR/.env.example $SCRIPT_DIR/.env"
echo "  nano $SCRIPT_DIR/.env"
