"""Auto API fulfillment handler: calls supplier API and falls back to manual Telegram on error."""

import logging
import os

import requests

from manual.handler import send_admin_telegram_notification

logger = logging.getLogger(__name__)


def is_auto_api_ready(mode_override=None):
    """Return True only when active mode is 'auto' and supplier credentials are set."""
    mode = (mode_override or os.getenv('FULFILLMENT_MODE', 'manual')).strip().lower()
    if mode != 'auto':
        return False
    api_url = os.getenv('SUPPLIER_API_URL', '').strip()
    api_key = os.getenv('SUPPLIER_API_KEY', '').strip()
    return bool(api_url and api_key)


def call_supplier_topup_api(payment_info):
    """Call external supplier API to deliver diamonds automatically."""
    api_url = os.getenv('SUPPLIER_API_URL', '').rstrip('/')
    api_key = os.getenv('SUPPLIER_API_KEY', '').strip()
    if not api_url or not api_key:
        return False, 'Supplier API credentials not configured'

    payload = {
        'game': payment_info['game'],
        'playerId': payment_info['player_id'],
        'zoneId': payment_info['zone_id'],
        'productCode': payment_info['item_code'],
        'referenceId': payment_info['transaction_id'],
    }
    headers = {
        'Authorization': f'Bearer {api_key}',
        'X-API-Key': api_key,
        'Content-Type': 'application/json',
    }
    try:
        resp = requests.post(api_url, json=payload, headers=headers, timeout=15)
        data = resp.json() if resp.content else {}
        ok = resp.ok and data.get('success', True) and data.get('status') not in ('FAILED', 'ERROR')
        if ok:
            order_ref = data.get('order_id') or data.get('orderId') or payment_info['transaction_id']
            return True, f'Auto-delivered via API (Ref: {order_ref})'
        err_msg = data.get('error') or data.get('message') or f'HTTP {resp.status_code}'
        return False, str(err_msg)
    except (requests.RequestException, ValueError) as e:
        logger.error(f"Supplier API call failed: {e}")
        return False, str(e)


def fulfill_auto(payment_info):
    """Try Auto API first; if it fails (e.g. out of balance), fall back to manual Telegram alert."""
    ok, note = call_supplier_topup_api(payment_info)
    f_status = 'AUTO_SUCCESS' if ok else 'AUTO_FAILED_FALLBACK'
    payment_info['fulfillment_status'] = f_status
    payment_info['fulfillment_note'] = note
    send_admin_telegram_notification(payment_info)
    return f_status, note
