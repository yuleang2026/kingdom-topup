"""Manual fulfillment handler: sends order details & command to seller's Telegram."""

import logging
import os
from datetime import datetime, timedelta, timezone

import requests

logger = logging.getLogger(__name__)
ICT_TIMEZONE = timezone(timedelta(hours=7))


def send_admin_telegram_notification(payment_info):
    """Send a formatted payment notification to the admin Telegram chat."""
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN', 'YOUR_TELEGRAM_BOT_TOKEN_HERE')
    chat_id = os.getenv('TELEGRAM_CHAT_ID', 'YOUR_TELEGRAM_CHAT_ID_HERE')

    if (
        not bot_token
        or not chat_id
        or bot_token == 'YOUR_TELEGRAM_BOT_TOKEN_HERE'
        or chat_id == 'YOUR_TELEGRAM_CHAT_ID_HERE'
    ):
        logger.info('Admin Telegram credentials not set or are placeholders. Skipping notification.')
        return False

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

    game = payment_info.get('game', 'N/A')
    player_id = payment_info.get('player_id', '')
    zone_id = payment_info.get('zone_id', '')
    item_code = payment_info.get('item_code', '')
    item_name = payment_info.get('item_name', item_code)
    amount = payment_info.get('amount', 0.0)
    md5 = payment_info.get('md5_hash', 'N/A')
    f_status = payment_info.get('fulfillment_status', 'MANUAL_REQUIRED')
    f_note = payment_info.get('fulfillment_note', '')

    if f_status == 'AUTO_SUCCESS':
        header = '⚡ *Auto Top-Up Delivered!*'
    elif f_status == 'AUTO_FAILED_FALLBACK':
        header = '⚠️ *Auto Top-Up Failed — Fulfill Manually!*'
    else:
        header = '👤 *Manual Top-Up Order Received!*'

    if zone_id:
        plain_cmd = f"{player_id} {zone_id} {item_code}"
    elif game == 'FF':
        plain_cmd = f"{player_id} 0 {item_code}"
    else:
        plain_cmd = f"{player_id} {item_code}"

    top_up_command = f"`{plain_cmd}`" if player_id and item_code else ''

    message_text = (
        f"{header}\n\n"
        f"🕹️ *Game:* {game}\n"
        f"👤 *Player ID:* `{player_id}`\n"
    )
    if zone_id:
        message_text += f"🌐 *Zone/Server:* `{zone_id}`\n"
    message_text += (
        f"💎 *Item:* *{item_name}*\n"
        f"💰 *Amount Paid:* ${amount:.2f} USD\n"
    )
    if f_note:
        message_text += f"📦 *Fulfillment:* {f_note}\n"
    message_text += (
        f"\n📋 *Top-Up Command ({game}):*\n{top_up_command}\n\n"
        f"🔒 *Transaction Hash:* `{md5}`\n"
        f"📅 *Date:* {datetime.now(ICT_TIMEZONE).strftime('%Y-%m-%d %H:%M:%S')}"
    )

    try:
        response = requests.post(
            url,
            json={'chat_id': chat_id, 'text': message_text, 'parse_mode': 'Markdown'},
            timeout=10,
        )
        response.raise_for_status()
        logger.info(f"Successfully sent admin Telegram notification for {md5}")

        if top_up_command:
            cmd_response = requests.post(
                url,
                json={'chat_id': chat_id, 'text': top_up_command, 'parse_mode': 'Markdown'},
                timeout=10,
            )
            cmd_response.raise_for_status()
        return True
    except requests.exceptions.RequestException as e:
        err_text = e.response.text if e.response else 'No response'
        logger.error(f"Error sending admin Telegram notification: {e} - Response: {err_text}")
        return False


def fulfill_manual(payment_info):
    """Process a manual-mode order by notifying the seller via Telegram."""
    payment_info['fulfillment_status'] = 'MANUAL_REQUIRED'
    payment_info['fulfillment_note'] = 'Manual top-up by seller'
    send_admin_telegram_notification(payment_info)
    return 'MANUAL_REQUIRED', 'Manual top-up by seller'
