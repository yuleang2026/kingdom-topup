import base64
import csv
import hashlib
import hmac
import io
import json
import logging
import os
import re
import secrets
import sqlite3
import tempfile
import time
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps

import qrcode
import requests
from flask import Flask, Response, jsonify, redirect, request, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash

from auto.handler import fulfill_auto, is_auto_api_ready
from catalog import (
    GAMES,
    GAMES_BY_CODE,
    get_game_catalog_for_client,
    get_mode_packages,
    get_package_for_mode,
    validate_player_input,
)
from manual.handler import fulfill_manual

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()],
)
logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')
DATA_DIR = os.path.join(BASE_DIR, 'data')


def _load_dotenv(path):
    """Load key=value pairs from a local .env file without overriding existing env vars."""
    if not os.path.isfile(path):
        return
    with open(path, 'r', encoding='utf-8') as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, val = line.split('=', 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key:
                os.environ.setdefault(key, val)


_load_dotenv(os.path.join(BASE_DIR, '.env'))

app = Flask(__name__)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
)
if os.getenv('ADMIN_PASSWORD', '') in ('', 'admin1234', 'change_me_1234'):
    logger.warning('SECURITY WARNING: Set a strong ADMIN_PASSWORD in .env before exposing /admin publicly.')
if not os.getenv('BAKONG_TOKEN', '').strip():
    logger.warning('BAKONG_TOKEN is not set in .env; dynamic KHQR generation works locally, but payment verification requires BAKONG_TOKEN.')

BAKONG_ID = os.getenv('BAKONG_ID', 'pich_panhavuth@aclb')
MERCHANT_NAME = os.getenv('MERCHANT_NAME', 'KINGDOM TOPUP')
MERCHANT_CITY = os.getenv('MERCHANT_CITY', 'Phnom Penh')
BAKONG_TOKEN = os.getenv('BAKONG_TOKEN', '').strip()
BAKONG_API_URL = os.getenv('BAKONG_API_URL', 'https://api-bakong.nbc.gov.kh').rstrip('/')
KUNCHHUN_API_URL = os.getenv('KUNCHHUN_API_URL', '').rstrip('/')

ICT_TIMEZONE = timezone(timedelta(hours=7))
PAYMENT_TTL_SECONDS = 180
DELAY_THRESHOLD_SECONDS = 300

DEFAULT_THEME = {
    'store_name': 'KINGDOM TOPUP',
    'logo_url': '/static/logo.svg',
    'banner_urls': [
        '/static/banner.svg',
        '/static/banner-2.svg',
    ],
    'support_url': 'https://t.me/loriyoungml',
    'primary_color': '#DC2626',
    'accent_color': '#FACC15',
    'bg_color': '#0B1120',
    'grid_cols': 4,
    'show_banner': True,
}


def resolve_db_path():
    """Return a writable SQLite path, falling back to temp dir on read-only hosts."""
    env_path = os.getenv('PAYMENTS_DB_PATH')
    if env_path:
        return env_path
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        if os.access(DATA_DIR, os.W_OK):
            return os.path.join(DATA_DIR, 'payments.db')
    except OSError:
        pass
    return os.path.join(tempfile.gettempdir(), 'payments.db')


# ponytail: SQLite persists across restarts/workers on single-node hosts (local/Render/Railway/VPS);
# multi-instance serverless hosts like Vercel need an external store (e.g., Upstash Redis / Postgres) if /tmp resets on cold start.
DB_PATH = resolve_db_path()


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


_INITIALIZED_DB_PATH = None


def init_db():
    """Create and migrate all tables (payments, settings, game_settings, expenses, package_overrides)."""
    global _INITIALIZED_DB_PATH
    if _INITIALIZED_DB_PATH == DB_PATH and os.path.exists(DB_PATH):
        return
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS payments (
                md5_hash TEXT PRIMARY KEY,
                transaction_id TEXT NOT NULL,
                player_id TEXT NOT NULL,
                zone_id TEXT NOT NULL,
                game TEXT NOT NULL,
                item_code TEXT NOT NULL,
                item_name TEXT NOT NULL,
                amount REAL NOT NULL,
                cost_amount REAL NOT NULL DEFAULT 0,
                profit_amount REAL NOT NULL DEFAULT 0,
                promo_code TEXT NOT NULL DEFAULT '',
                discount_amount REAL NOT NULL DEFAULT 0,
                status TEXT NOT NULL,
                fulfillment_mode TEXT NOT NULL DEFAULT 'manual',
                fulfillment_status TEXT NOT NULL DEFAULT 'PENDING',
                fulfillment_note TEXT NOT NULL DEFAULT '',
                error_message TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                expires_at REAL NOT NULL
            )
            """
        )
        existing_cols = {
            row['name'] for row in conn.execute('PRAGMA table_info(payments)').fetchall()
        }
        for col, definition in (
            ('cost_amount', 'REAL NOT NULL DEFAULT 0'),
            ('profit_amount', 'REAL NOT NULL DEFAULT 0'),
            ('promo_code', "TEXT NOT NULL DEFAULT ''"),
            ('discount_amount', 'REAL NOT NULL DEFAULT 0'),
            ('fulfillment_mode', "TEXT NOT NULL DEFAULT 'manual'"),
            ('fulfillment_status', "TEXT NOT NULL DEFAULT 'PENDING'"),
            ('fulfillment_note', "TEXT NOT NULL DEFAULT ''"),
            ('error_message', "TEXT NOT NULL DEFAULT ''"),
        ):
            if col not in existing_cols:
                conn.execute(f'ALTER TABLE payments ADD COLUMN {col} {definition}')

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS promo_codes (
                code TEXT PRIMARY KEY,
                discount_type TEXT NOT NULL,
                discount_value REAL NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                uses INTEGER NOT NULL DEFAULT 0,
                max_uses INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS game_settings (
                slug TEXT PRIMARY KEY,
                enabled INTEGER NOT NULL DEFAULT 1,
                sort_order INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL DEFAULT 'General',
                created_at REAL NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS package_overrides (
                mode TEXT NOT NULL,
                slug TEXT NOT NULL,
                item_code TEXT NOT NULL,
                sell_price REAL NOT NULL,
                cost_price REAL NOT NULL,
                PRIMARY KEY (mode, slug, item_code)
            )
            """
        )

        for idx, slug in enumerate(GAMES.keys()):
            conn.execute(
                'INSERT OR IGNORE INTO game_settings (slug, enabled, sort_order) VALUES (?, 1, ?)',
                (slug, idx),
            )
    _INITIALIZED_DB_PATH = DB_PATH


init_db()


def _resolve_secret_key():
    env_key = os.getenv('FLASK_SECRET_KEY', '').strip()
    if env_key:
        return env_key
    init_db()
    with get_db() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = 'flask_secret_key'").fetchone()
        if row and row['value']:
            return row['value']
        generated = secrets.token_hex(32)
        conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('flask_secret_key', ?)", (generated,))
    return generated


app.secret_key = _resolve_secret_key()


def get_effective_fulfillment_mode():
    """Return store fulfillment mode ('manual' or 'auto') configured in .env / environment."""
    env_mode = os.getenv('FULFILLMENT_MODE', 'manual').strip().lower()
    return env_mode if env_mode in ('manual', 'auto') else 'manual'


def get_store_theme():
    """Return store theme & layout settings."""
    init_db()
    with get_db() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = 'theme'").fetchone()
    theme = dict(DEFAULT_THEME)
    if row:
        try:
            saved = json.loads(row['value'])
            if isinstance(saved, dict):
                theme.update(saved)
        except json.JSONDecodeError:
            pass
    return theme


def get_game_settings_ordered():
    """Return list of game configs ordered by sort_order with enabled flag."""
    init_db()
    with get_db() as conn:
        rows = conn.execute('SELECT slug, enabled, sort_order FROM game_settings ORDER BY sort_order ASC').fetchall()
    settings_map = {r['slug']: {'enabled': bool(r['enabled']), 'sort_order': int(r['sort_order'])} for r in rows}
    ordered = []
    for idx, (slug, cfg) in enumerate(GAMES.items()):
        meta = settings_map.get(slug, {'enabled': True, 'sort_order': idx})
        ordered.append((slug, cfg, meta['enabled'], meta['sort_order']))
    ordered.sort(key=lambda x: x[3])
    return ordered


def get_package_overrides(mode, slug):
    """Return {item_code: {sell_price, cost_price}} for a given mode & game slug."""
    init_db()
    with get_db() as conn:
        rows = conn.execute(
            'SELECT item_code, sell_price, cost_price FROM package_overrides WHERE mode = ? AND slug = ?',
            (mode, slug),
        ).fetchall()
    return {
        r['item_code']: {'sell_price': float(r['sell_price']), 'cost_price': float(r['cost_price'])}
        for r in rows
    }


def verify_admin_credentials(username, password):
    """Verify admin username & password against SQLite password hash (if set) or env vars."""
    expected_user = os.getenv('ADMIN_USERNAME', 'admin')
    if not hmac.compare_digest(username, expected_user):
        return False
    init_db()
    with get_db() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = 'admin_password_hash'").fetchone()
    if row and row['value']:
        return check_password_hash(row['value'], password)
    expected_pass = os.getenv('ADMIN_PASSWORD', 'admin1234')
    return hmac.compare_digest(password, expected_pass)


def calculate_promo_discount(promo_code, base_amount):
    """Validate promo code and return (promo_row_or_none, discount_amount, final_amount, error_msg)."""
    code = str(promo_code or '').strip().upper()
    if not code:
        return None, 0.0, base_amount, None

    init_db()
    with get_db() as conn:
        row = conn.execute('SELECT * FROM promo_codes WHERE code = ?', (code,)).fetchone()
    if not row or not row['active']:
        return None, 0.0, base_amount, 'Invalid or inactive promo code'
    if row['max_uses'] > 0 and row['uses'] >= row['max_uses']:
        return None, 0.0, base_amount, 'Promo code usage limit reached'

    if row['discount_type'] == 'percent':
        discount = round(base_amount * (float(row['discount_value']) / 100.0), 2)
    else:
        discount = round(float(row['discount_value']), 2)

    final_amount = max(0.05, round(base_amount - discount, 2))
    actual_discount = round(base_amount - final_amount, 2)
    return dict(row), actual_discount, final_amount, None


def admin_required(fn):
    """Protect admin API endpoints with Flask session auth."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if request.method == 'OPTIONS':
            return '', 204
        if not session.get('admin_logged_in'):
            return jsonify({'error': 'Unauthorized'}), 401
        return fn(*args, **kwargs)
    return wrapper


@app.after_request
def add_cors_headers(response):
    if not request.path.startswith('/api/admin/'):
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    return response


def _khqr_tlv(tag, value):
    """Encode one EMVCo / NBC KHQR TLV field."""
    val_str = str(value)
    return f"{tag}{len(val_str):02d}{val_str}"


def _crc16_ccitt(data_str):
    """Compute EMVCo CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF)."""
    crc = 0xFFFF
    for byte in data_str.encode('utf-8'):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    return f"{crc:04X}"


def generate_bakong_khqr_local(amount, bakongid, merchantname='KINGDOM TOPUP', city='Phnom Penh'):
    """Build an official NBC Dynamic KHQR payload, md5 hash, and styled KHQR image using bakong_khqr."""
    clean_name = re.sub(r'[^\x20-\x7e]', '', str(merchantname or 'KINGDOM TOPUP')).strip()[:25].upper() or 'KINGDOM TOPUP'
    clean_city = re.sub(r'[^\x20-\x7e]', '', str(city or 'Phnom Penh')).strip()[:15] or 'Phnom Penh'
    bill_no = f"KT-{uuid.uuid4().hex[:10].upper()}"
    try:
        from bakong_khqr import KHQR
        khqr = KHQR(BAKONG_TOKEN or 'offline')
        khqr_resp = khqr.create_qr(
            account_id=bakongid,
            merchant_name=clean_name,
            merchant_city=clean_city,
            amount=round(float(amount), 2),
            currency='USD',
            store_label=clean_name,
            phone_number=os.getenv('STORE_PHONE', '85500000000'),
            bill_number=bill_no,
            terminal_label='Web-01',
        )
        khqr_str = str(khqr_resp)
        md5_hash = khqr.generate_md5(khqr_str)
        qr_b64 = khqr.qr_image(khqr_str, format='base64_uri')
        return {'md5': md5_hash, 'qr': qr_b64, 'khqr_string': khqr_str, 'qr_image_base64': qr_b64, 'merchant': clean_name}
    except Exception as e:
        logger.warning(f"bakong_khqr fallback to local TLV: {e}")

    now_ms = int(time.time() * 1000)
    exp_ms = now_ms + (10 * 60 * 1000)
    amt_str = f"{float(amount):.2f}".rstrip('0').rstrip('.')
    payload_no_crc = (
        _khqr_tlv('00', '01')
        + _khqr_tlv('01', '12')
        + _khqr_tlv('29', _khqr_tlv('00', bakongid))
        + _khqr_tlv('52', '5999')
        + _khqr_tlv('53', '840')
        + _khqr_tlv('54', amt_str)
        + _khqr_tlv('58', 'KH')
        + _khqr_tlv('59', clean_name)
        + _khqr_tlv('60', clean_city)
        + _khqr_tlv('62', _khqr_tlv('01', bill_no))
        + _khqr_tlv('99', _khqr_tlv('00', now_ms) + _khqr_tlv('01', exp_ms))
        + '6304'
    )
    khqr_str = payload_no_crc + _crc16_ccitt(payload_no_crc)
    md5_hash = hashlib.md5(khqr_str.encode('utf-8')).hexdigest()

    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=2)
    qr.add_data(khqr_str)
    qr.make(fit=True)
    img = qr.make_image(fill_color='#000000', back_color='#FFFFFF')
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    qr_b64 = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')
    return {'md5': md5_hash, 'qr': qr_b64, 'khqr_string': khqr_str, 'qr_image_base64': qr_b64, 'merchant': clean_name}


def create_qr_external(amount, bakongid, merchantname):
    """Generate dynamic Bakong KHQR locally (or via custom relay if configured)."""
    if KUNCHHUN_API_URL:
        url = f"{KUNCHHUN_API_URL}/khqr/create"
        params = {'amount': f"{amount:.2f}", 'bakongid': bakongid, 'merchantname': merchantname}
        try:
            response = requests.get(url, params=params, timeout=8)
            response.raise_for_status()
            data = response.json()
            if isinstance(data, dict) and data.get('md5'):
                return data
        except (requests.RequestException, json.JSONDecodeError) as e:
            logger.warning(f"External QR relay failed, using local Bakong KHQR: {e}")
    return generate_bakong_khqr_local(amount, bakongid, merchantname, MERCHANT_CITY)


def check_payment_external(md5, bakongid):
    """Check if payment has been completed via Bakong Open API (or optional external relay)."""
    if BAKONG_TOKEN:
        try:
            res = requests.post(
                f"{BAKONG_API_URL}/v1/check_transaction_by_md5",
                headers={'Authorization': f'Bearer {BAKONG_TOKEN}', 'Content-Type': 'application/json'},
                json={'md5': md5},
                timeout=8,
            )
            if res.status_code == 200:
                body = res.json()
                return body.get('responseCode') == 0 and bool(body.get('data'))
            logger.warning(f"Bakong Open API HTTP {res.status_code}: {res.text[:160]}")
        except (requests.RequestException, json.JSONDecodeError) as e:
            logger.error(f"Error calling Bakong Open API: {e}")
    if KUNCHHUN_API_URL:
        url = f"{KUNCHHUN_API_URL}/check_by_md5"
        try:
            response = requests.get(url, params={'md5': md5, 'bakongid': bakongid}, timeout=8)
            response.raise_for_status()
            data = response.json()
            return data.get('responseCode') == 0
        except (requests.RequestException, json.JSONDecodeError) as e:
            logger.error(f"Error calling check_payment API: {e}")
    return False


def fetch_qr_data_uri(qr_image_url):
    """Resolve an external QR URL or data URI into a displayable image URI."""
    if qr_image_url and qr_image_url.startswith('http'):
        logger.info(f"API returned URL. Fetching image from: {qr_image_url}")
        try:
            image_response = requests.get(qr_image_url, timeout=10)
            image_response.raise_for_status()
            content_type = image_response.headers.get('Content-Type', '')
            if content_type.startswith('image/'):
                base64_data = base64.b64encode(image_response.content).decode('utf-8')
                return f"data:{content_type};base64,{base64_data}"
            logger.warning(f"URL did not return an image. Content-Type: {content_type}")
            return qr_image_url
        except requests.RequestException as e:
            logger.error(f"Failed to download image from URL {qr_image_url}: {e}")
            return qr_image_url
    if qr_image_url and qr_image_url.startswith('data:image'):
        return qr_image_url
    raise ValueError(f"API returned invalid 'qr' field: {qr_image_url}")


# --- FRONTEND ROUTES ---

@app.route('/', methods=['GET'])
@app.route('/index.html', methods=['GET'])
@app.route('/voth.html', methods=['GET'])
def serve_home():
    return send_from_directory(STATIC_DIR, 'index.html')


@app.route('/topup.html', methods=['GET'])
@app.route('/mobile-legends', methods=['GET'])
@app.route('/mobile-legends.html', methods=['GET'])
def serve_topup():
    return send_from_directory(STATIC_DIR, 'topup.html')


@app.route('/game/<slug>', methods=['GET'])
def serve_game_page(slug):
    if slug not in GAMES:
        return redirect('/')
    return send_from_directory(STATIC_DIR, 'topup.html')


@app.route('/free-fire', methods=['GET'])
def serve_free_fire_redirect():
    return redirect('/topup.html?game=free-fire')


@app.route('/admin', methods=['GET'])
@app.route('/admin.html', methods=['GET'])
def serve_admin_panel():
    mode = get_effective_fulfillment_mode()
    panel_dir = os.path.join(BASE_DIR, 'auto' if mode == 'auto' else 'manual')
    return send_from_directory(panel_dir, 'panel.html')


# --- PUBLIC STORE CONFIG & CATALOG ROUTES ---

@app.route('/api/store-config', methods=['GET', 'OPTIONS'])
def public_store_config():
    """Return store theme, layout, and active mode for storefront pages."""
    if request.method == 'OPTIONS':
        return '', 204
    return jsonify({**get_store_theme(), 'active_mode': get_effective_fulfillment_mode()})


@app.route('/api/games', methods=['GET', 'OPTIONS'])
def list_games():
    """Return enabled games ordered by sort_order for the current fulfillment mode."""
    if request.method == 'OPTIONS':
        return '', 204
    active_mode = get_effective_fulfillment_mode()
    summary = []
    for slug, cfg, enabled, _order in get_game_settings_ordered():
        if not enabled:
            continue
        pkgs = get_mode_packages(slug, active_mode)
        pkg_count = len(pkgs['popular']) + len(pkgs['all'])
        if pkg_count == 0:
            continue
        summary.append({
            'slug': cfg['slug'],
            'code': cfg['code'],
            'name': cfg['name'],
            'icon': cfg['icon'],
            'currency_unit': cfg['currency_unit'],
            'available': True,
            'active_mode': active_mode,
            'package_count': pkg_count,
        })
    return jsonify({'games': summary, 'active_mode': active_mode})


@app.route('/api/games/<slug>', methods=['GET', 'OPTIONS'])
def get_game_detail(slug):
    """Return configuration and packages for an enabled game in the active fulfillment mode."""
    if request.method == 'OPTIONS':
        return '', 204
    slug_clean = slug.lower()
    ordered = {s: en for s, _cfg, en, _o in get_game_settings_ordered()}
    if slug_clean not in ordered or not ordered[slug_clean]:
        return jsonify({'error': 'This game is currently disabled by the store owner.'}), 404

    active_mode = get_effective_fulfillment_mode()
    overrides = get_package_overrides(active_mode, slug_clean)
    payload = get_game_catalog_for_client(slug_clean, active_mode=active_mode, overrides=overrides)
    if not payload or (not payload['popular_packages'] and not payload['packages']):
        return jsonify({'error': 'Game not available in current mode'}), 404
    return jsonify(payload)


# --- PUBLIC ORDER TRACKING & PROMO ROUTES ---

@app.route('/api/orders/track/<query>', methods=['GET', 'OPTIONS'])
def track_order(query):
    """Allow customers to check order status by Transaction ID (TRX...) or Player ID."""
    if request.method == 'OPTIONS':
        return '', 204
    q = str(query or '').strip()
    if len(q) < 3:
        return jsonify({'error': 'Please enter a valid Transaction ID or Player ID'}), 400
    init_db()
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT transaction_id, game, player_id, item_name, amount, status, fulfillment_status, created_at
            FROM payments
            WHERE UPPER(transaction_id) = UPPER(?) OR player_id = ?
            ORDER BY created_at DESC LIMIT 10
            """,
            (q, q),
        ).fetchall()
    is_trx_lookup = q.upper().startswith('TRX')
    results = []
    for r in rows:
        pid = str(r['player_id'] or '')
        display_pid = pid if is_trx_lookup else (f"{pid[:2]}***{pid[-2:]}" if len(pid) > 4 else '***')
        results.append({
            'transaction_id': r['transaction_id'],
            'game': r['game'],
            'player_id': display_pid,
            'item_name': r['item_name'],
            'amount': round(float(r['amount']), 2),
            'status': r['status'],
            'fulfillment_status': r['fulfillment_status'],
            'created_at_str': datetime.fromtimestamp(r['created_at'], ICT_TIMEZONE).strftime('%Y-%m-%d %H:%M:%S'),
        })
    return jsonify({'orders': results})


@app.route('/api/orders/recent', methods=['GET', 'OPTIONS'])
def recent_orders():
    """Return latest 8 orders with masked player IDs for the public live-orders feed."""
    if request.method == 'OPTIONS':
        return '', 204
    init_db()
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT game, player_id, item_name, amount, status, fulfillment_status, created_at
            FROM payments
            ORDER BY created_at DESC LIMIT 8
            """
        ).fetchall()
    results = []
    for r in rows:
        pid = str(r['player_id'] or '')
        masked = f"{pid[:2]}***{pid[-2:]}" if len(pid) > 4 else '***'
        results.append({
            'game': r['game'],
            'masked_player': masked,
            'item_name': r['item_name'],
            'amount': round(float(r['amount']), 2),
            'status': r['status'],
            'fulfillment_status': r['fulfillment_status'],
            'created_at_str': datetime.fromtimestamp(r['created_at'], ICT_TIMEZONE).strftime('%H:%M:%S'),
        })
    return jsonify({'orders': results})


@app.route('/api/promo/validate', methods=['POST', 'OPTIONS'])
def validate_promo_endpoint():
    """Validate a promo code against a selected package before payment."""
    if request.method == 'OPTIONS':
        return '', 204
    data = request.get_json(silent=True) or {}
    raw_game = str(data.get('game', '')).strip()
    item_code = str(data.get('itemCode', '')).strip()
    promo_code = str(data.get('promoCode', '')).strip()
    mode = get_effective_fulfillment_mode()

    game_cfg = GAMES_BY_CODE.get(raw_game.upper()) or GAMES.get(raw_game.lower())
    if not game_cfg:
        return jsonify({'valid': False, 'error': 'Unsupported game'}), 400
    overrides = get_package_overrides(mode, game_cfg['slug'])
    pkg = get_package_for_mode(game_cfg['slug'], item_code, mode, overrides=overrides)
    if not pkg:
        return jsonify({'valid': False, 'error': 'Invalid package'}), 400

    base_amount = round(float(pkg['price']), 2)
    promo, discount_amount, final_amount, err = calculate_promo_discount(promo_code, base_amount)
    if err or not promo:
        return jsonify({'valid': False, 'error': err or 'Invalid promo code'}), 400
    return jsonify({
        'valid': True,
        'code': promo['code'],
        'discount_type': promo['discount_type'],
        'discount_value': promo['discount_value'],
        'original_amount': base_amount,
        'discount_amount': discount_amount,
        'final_amount': final_amount,
    })


# --- PAYMENT API ROUTES ---

@app.route('/api/create-payment', methods=['POST', 'OPTIONS'])
def create_payment():
    """Create a KHQR payment session using authoritative server-side prices and profit tracking."""
    if request.method == 'OPTIONS':
        return '', 204

    try:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({'error': 'Invalid JSON payload', 'status': 'ERROR'}), 400

        logger.info(f"Received create-payment request: {data}")

        raw_game = str(data.get('game', '')).strip()
        player_id = str(data.get('playerId', '')).strip()
        zone_id = str(data.get('zoneId', '')).strip()
        item_code = str(data.get('itemCode', '')).strip()
        fulfillment_mode = get_effective_fulfillment_mode()

        if fulfillment_mode == 'auto' and not is_auto_api_ready('auto'):
            return jsonify({
                'error': 'Auto API is currently unavailable. Please contact store support.',
                'status': 'ERROR',
                'error_code': 'AUTO_API_UNAVAILABLE',
            }), 503

        game_cfg = GAMES_BY_CODE.get(raw_game.upper()) or GAMES.get(raw_game.lower())
        if not game_cfg:
            return jsonify({'error': 'Unsupported game', 'status': 'ERROR'}), 400

        ordered = {s: en for s, _cfg, en, _o in get_game_settings_ordered()}
        if not ordered.get(game_cfg['slug'], False):
            return jsonify({'error': 'This game is currently disabled.', 'status': 'ERROR'}), 400

        valid, normalized_zone, err_msg = validate_player_input(game_cfg, player_id, zone_id)
        if not valid:
            return jsonify({'error': err_msg, 'status': 'ERROR'}), 400

        overrides = get_package_overrides(fulfillment_mode, game_cfg['slug'])
        pkg = get_package_for_mode(game_cfg['slug'], item_code, fulfillment_mode, overrides=overrides)
        if not pkg:
            return jsonify({'error': 'Unknown or unavailable package for selected mode', 'status': 'ERROR'}), 400

        amount = round(float(pkg['price']), 2)
        promo_code_in = str(data.get('promoCode', '')).strip().upper()
        promo_row, discount_amount, final_amount, promo_err = calculate_promo_discount(promo_code_in, amount)
        if promo_code_in and promo_err:
            return jsonify({'error': promo_err, 'status': 'ERROR'}), 400

        cost_amount = round(float(pkg.get('cost', round(amount * 0.88, 2))), 2)
        profit_amount = round(final_amount - cost_amount, 2)
        applied_promo = promo_row['code'] if promo_row else ''
        item_name = pkg['name']
        game_code = game_cfg['code']
        transaction_id = f"TRX{str(uuid.uuid4())[:8].upper()}"

        logger.info(f"Generating QR code for {game_code} ${final_amount:.2f} ({fulfillment_mode})...")
        qr_data = create_qr_external(final_amount, BAKONG_ID, MERCHANT_NAME)

        if not qr_data or 'md5' not in qr_data or 'qr' not in qr_data:
            logger.error(f"Failed to get valid data from external QR API. Response: {qr_data}")
            api_error = qr_data.get('error', 'Payment gateway unreachable') if isinstance(qr_data, dict) else 'Payment gateway unreachable'
            return jsonify({
                'error': f'Payment gateway error: {api_error}',
                'status': 'ERROR',
                'error_code': 'GATEWAY_ERROR',
            }), 502

        md5_hash = str(qr_data['md5'])
        qr_image_base64 = fetch_qr_data_uri(qr_data['qr'])
        now = time.time()

        init_db()
        with get_db() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO payments (
                    md5_hash, transaction_id, player_id, zone_id, game,
                    item_code, item_name, amount, cost_amount, profit_amount,
                    promo_code, discount_amount, status,
                    fulfillment_mode, fulfillment_status, fulfillment_note, error_message,
                    created_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    md5_hash,
                    transaction_id,
                    player_id,
                    normalized_zone,
                    game_code,
                    item_code,
                    item_name,
                    final_amount,
                    cost_amount,
                    profit_amount,
                    applied_promo,
                    discount_amount,
                    'PENDING',
                    fulfillment_mode,
                    'PENDING',
                    '',
                    '',
                    now,
                    now + PAYMENT_TTL_SECONDS,
                ),
            )

        return jsonify({
            'amount': final_amount,
            'original_amount': amount,
            'discount_amount': discount_amount,
            'promo_code': applied_promo,
            'md5': md5_hash,
            'qr_image_base64': qr_image_base64,
            'transaction_id': transaction_id,
            'fulfillment_mode': fulfillment_mode,
        }), 200

    except Exception as e:
        logger.exception(f"Internal server error in create_payment: {e}")
        return jsonify({
            'error': 'Payment creation failed temporarily. Please try again.',
            'status': 'ERROR',
            'error_code': 'SERVER_CRASH',
        }), 500


@app.route('/api/check-payment/<md5_hash>', methods=['GET', 'OPTIONS'])
def check_payment(md5_hash):
    """Poll payment status by MD5 hash and dispatch to auto/ or manual/ handler."""
    if request.method == 'OPTIONS':
        return '', 204

    try:
        init_db()
        with get_db() as conn:
            row = conn.execute(
                'SELECT * FROM payments WHERE md5_hash = ?',
                (md5_hash,),
            ).fetchone()

            if row is None:
                logger.warning(f"Check payment: Session not found for md5_hash {md5_hash}")
                return jsonify({
                    'message': 'Payment session not found or expired',
                    'status': 'EXPIRED',
                }), 404

            payment_data = dict(row)
            elapsed = max(0, int(time.time() - payment_data['created_at']))

            if payment_data['status'] == 'PAID':
                return jsonify({
                    'message': 'Payment successful',
                    'status': 'PAID',
                    'transaction_id': payment_data['transaction_id'],
                    'fulfillment_mode': payment_data['fulfillment_mode'],
                    'fulfillment_status': payment_data['fulfillment_status'],
                    'fulfillment_note': payment_data['fulfillment_note'],
                    'error_message': payment_data.get('error_message', ''),
                    'elapsed_seconds': elapsed,
                })

            if time.time() > payment_data['expires_at']:
                conn.execute(
                    "DELETE FROM payments WHERE md5_hash = ? AND status = 'PENDING'",
                    (md5_hash,),
                )
                return jsonify({
                    'message': 'Payment session expired',
                    'status': 'EXPIRED',
                    'elapsed_seconds': elapsed,
                }), 404

        is_paid = check_payment_external(md5_hash, BAKONG_ID)

        if is_paid:
            with get_db() as conn:
                cursor = conn.execute(
                    "UPDATE payments SET status = 'PAID' WHERE md5_hash = ? AND status = 'PENDING'",
                    (md5_hash,),
                )
                updated = cursor.rowcount == 1

            if updated:
                if payment_data.get('promo_code'):
                    with get_db() as conn:
                        conn.execute(
                            'UPDATE promo_codes SET uses = uses + 1 WHERE code = ? AND (max_uses = 0 OR uses < max_uses)',
                            (payment_data['promo_code'],),
                        )
                if payment_data['fulfillment_mode'] == 'auto':
                    f_status, note = fulfill_auto(payment_data)
                else:
                    f_status, note = fulfill_manual(payment_data)

                err_msg = note if f_status == 'AUTO_FAILED_FALLBACK' else ''
                with get_db() as conn:
                    conn.execute(
                        """
                        UPDATE payments
                        SET fulfillment_status = ?, fulfillment_note = ?, error_message = ?
                        WHERE md5_hash = ?
                        """,
                        (f_status, note, err_msg, md5_hash),
                    )
                payment_data['fulfillment_status'] = f_status
                payment_data['fulfillment_note'] = note
                payment_data['error_message'] = err_msg

            return jsonify({
                'message': 'Payment successful',
                'status': 'PAID',
                'transaction_id': payment_data['transaction_id'],
                'fulfillment_mode': payment_data['fulfillment_mode'],
                'fulfillment_status': payment_data['fulfillment_status'],
                'fulfillment_note': payment_data['fulfillment_note'],
                'error_message': payment_data.get('error_message', ''),
                'elapsed_seconds': elapsed,
            })

        return jsonify({
            'message': 'Payment not yet received',
            'status': 'PENDING',
            'elapsed_seconds': elapsed,
        })

    except Exception as e:
        logger.exception(f"Internal server error in check_payment for {md5_hash}: {e}")
        return jsonify({
            'error': 'Payment verification encountered an error. Please retry.',
            'status': 'ERROR',
            'error_code': 'SERVER_CRASH',
        }), 500


# ponytail: single-process in-memory failed-login throttle (resets on restart / per worker)
_ADMIN_LOGIN_FAILS = {}


@app.route('/api/admin/login', methods=['POST', 'OPTIONS'])
def admin_login():
    if request.method == 'OPTIONS':
        return '', 204
    ip = request.remote_addr or 'unknown'
    now = time.time()
    rec = _ADMIN_LOGIN_FAILS.get(ip)
    if rec and rec['until'] > now:
        return jsonify({'error': 'Too many failed login attempts. Try again in 1 minute.'}), 429

    data = request.get_json(silent=True) or {}
    username = str(data.get('username', '')).strip()
    password = str(data.get('password', ''))

    if verify_admin_credentials(username, password):
        _ADMIN_LOGIN_FAILS.pop(ip, None)
        session['admin_logged_in'] = True
        session['admin_user'] = username
        return jsonify({'ok': True, 'username': username})

    fails = (rec['count'] + 1) if (rec and now - rec['last'] < 300) else 1
    _ADMIN_LOGIN_FAILS[ip] = {
        'count': fails,
        'last': now,
        'until': now + 60 if fails >= 5 else 0,
    }
    return jsonify({'error': 'Invalid username or password'}), 401


@app.route('/api/admin/logout', methods=['POST', 'OPTIONS'])
def admin_logout():
    if request.method == 'OPTIONS':
        return '', 204
    session.clear()
    return jsonify({'ok': True})


@app.route('/api/admin/me', methods=['GET'])
def admin_me():
    return jsonify({
        'logged_in': bool(session.get('admin_logged_in')),
        'username': session.get('admin_user') if session.get('admin_logged_in') else None,
    })


@app.route('/api/admin/dashboard', methods=['GET', 'OPTIONS'])
@admin_required
def admin_dashboard():
    init_db()
    now = time.time()
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM payments ORDER BY created_at DESC LIMIT 100').fetchall()
        stats = conn.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN status = 'PAID' THEN amount ELSE 0 END), 0) AS money_in,
                COALESCE(SUM(CASE WHEN status = 'PAID' THEN cost_amount ELSE 0 END), 0) AS order_cost,
                SUM(CASE WHEN status = 'PAID' THEN 1 ELSE 0 END) AS paid_orders,
                SUM(CASE WHEN status = 'PENDING' THEN 1 ELSE 0 END) AS pending_orders,
                SUM(CASE WHEN status = 'PAID' AND fulfillment_status IN ('MANUAL_REQUIRED', 'AUTO_FAILED_FALLBACK') THEN 1 ELSE 0 END) AS manual_pending,
                SUM(CASE WHEN status = 'PAID' AND fulfillment_status = 'AUTO_SUCCESS' THEN 1 ELSE 0 END) AS auto_orders,
                SUM(CASE WHEN status = 'PAID' AND fulfillment_status IN ('AUTO_FAILED_FALLBACK', 'ORDER_ERROR') THEN 1 ELSE 0 END) AS error_orders
            FROM payments
            """
        ).fetchone()
        exp_rows = conn.execute('SELECT * FROM expenses ORDER BY created_at DESC LIMIT 50').fetchall()
        exp_sum_row = conn.execute('SELECT COALESCE(SUM(amount), 0) AS total_exp FROM expenses').fetchone()
        paid_for_daily = conn.execute(
            'SELECT amount, cost_amount, created_at FROM payments WHERE status = ? ORDER BY created_at DESC LIMIT 500',
            ('PAID',),
        ).fetchall()
        promo_rows = conn.execute('SELECT * FROM promo_codes ORDER BY created_at DESC').fetchall()

    daily_map = {}
    for pr in paid_for_daily:
        day_str = datetime.fromtimestamp(pr['created_at'], ICT_TIMEZONE).strftime('%Y-%m-%d')
        bucket = daily_map.setdefault(day_str, {'date': day_str, 'orders': 0, 'money_in': 0.0, 'cost': 0.0, 'profit': 0.0})
        amt = float(pr['amount'] or 0)
        cst = float(pr['cost_amount'] or 0)
        bucket['orders'] += 1
        bucket['money_in'] = round(bucket['money_in'] + amt, 2)
        bucket['cost'] = round(bucket['cost'] + cst, 2)
        bucket['profit'] = round(bucket['money_in'] - bucket['cost'], 2)
    daily_stats = sorted(daily_map.values(), key=lambda x: x['date'], reverse=True)[:14]

    orders = []
    error_alerts = []
    delayed_alerts = []
    for r in rows:
        item = dict(r)
        age = max(0, int(now - item['created_at']))
        is_waiting = item['status'] == 'PAID' and item['fulfillment_status'] in ('MANUAL_REQUIRED', 'AUTO_FAILED_FALLBACK')
        item['is_delayed'] = bool(is_waiting and age >= DELAY_THRESHOLD_SECONDS)
        item['age_seconds'] = age
        item['created_at_str'] = datetime.fromtimestamp(item['created_at'], ICT_TIMEZONE).strftime('%Y-%m-%d %H:%M:%S')
        orders.append(item)

        if item['status'] == 'PAID' and item['fulfillment_status'] in ('AUTO_FAILED_FALLBACK', 'ORDER_ERROR'):
            error_alerts.append(item)
        elif item['is_delayed']:
            delayed_alerts.append(item)

    expenses = []
    for er in exp_rows:
        e_dict = dict(er)
        e_dict['created_at_str'] = datetime.fromtimestamp(e_dict['created_at'], ICT_TIMEZONE).strftime('%Y-%m-%d %H:%M:%S')
        expenses.append(e_dict)

    money_in = round(float(stats['money_in'] or 0), 2)
    order_cost = round(float(stats['order_cost'] or 0), 2)
    extra_expenses = round(float(exp_sum_row['total_exp'] or 0), 2)
    money_out = round(order_cost + extra_expenses, 2)
    net_profit = round(money_in - money_out, 2)

    active_mode = get_effective_fulfillment_mode()
    games_admin = []
    for slug, cfg, enabled, sort_order in get_game_settings_ordered():
        pkgs = get_mode_packages(slug, active_mode)
        games_admin.append({
            'slug': slug,
            'code': cfg['code'],
            'name': cfg['name'],
            'icon': cfg['icon'],
            'enabled': enabled,
            'sort_order': sort_order,
            'has_packages_in_mode': bool(pkgs['popular'] or pkgs['all']),
        })

    return jsonify({
        'summary': {
            'money_in': money_in,
            'total_revenue': money_in,
            'order_cost': order_cost,
            'extra_expenses': extra_expenses,
            'money_out': money_out,
            'net_profit': net_profit,
            'paid_orders': int(stats['paid_orders'] or 0),
            'pending_orders': int(stats['pending_orders'] or 0),
            'manual_pending': int(stats['manual_pending'] or 0),
            'auto_orders': int(stats['auto_orders'] or 0),
            'error_orders': int(stats['error_orders'] or 0),
            'delayed_orders': len(delayed_alerts),
        },
        'fulfillment_mode': active_mode,
        'auto_api_configured': bool(
            os.getenv('SUPPLIER_API_URL', '').strip() and os.getenv('SUPPLIER_API_KEY', '').strip()
        ),
        'theme': get_store_theme(),
        'games': games_admin,
        'expenses': expenses,
        'daily_stats': daily_stats,
        'promos': [dict(p) for p in promo_rows],
        'orders': orders,
        'alerts': {
            'errors': error_alerts[:5],
            'delayed': delayed_alerts[:5],
        },
    })


@app.route('/api/admin/games/toggle', methods=['POST', 'OPTIONS'])
@admin_required
def admin_toggle_game():
    data = request.get_json(silent=True) or {}
    slug = str(data.get('slug', '')).strip().lower()
    if slug not in GAMES:
        return jsonify({'error': 'Unknown game'}), 404
    enabled = 1 if data.get('enabled', True) else 0
    with get_db() as conn:
        conn.execute('UPDATE game_settings SET enabled = ? WHERE slug = ?', (enabled, slug))
    return jsonify({'ok': True, 'slug': slug, 'enabled': bool(enabled)})


@app.route('/api/admin/games/move', methods=['POST', 'OPTIONS'])
@admin_required
def admin_move_game():
    data = request.get_json(silent=True) or {}
    slug = str(data.get('slug', '')).strip().lower()
    direction = str(data.get('direction', '')).strip().lower()
    if slug not in GAMES or direction not in ('up', 'down'):
        return jsonify({'error': 'Invalid game or direction'}), 400

    ordered = get_game_settings_ordered()
    idx = next((i for i, item in enumerate(ordered) if item[0] == slug), None)
    if idx is None:
        return jsonify({'error': 'Game not found'}), 404

    swap_idx = idx - 1 if direction == 'up' else idx + 1
    if 0 <= swap_idx < len(ordered):
        slugs = [item[0] for item in ordered]
        slugs[idx], slugs[swap_idx] = slugs[swap_idx], slugs[idx]
        with get_db() as conn:
            for order_pos, s in enumerate(slugs):
                conn.execute('UPDATE game_settings SET sort_order = ? WHERE slug = ?', (order_pos, s))
    return jsonify({'ok': True})


def _safe_http_url(raw_url, fallback=''):
    u = str(raw_url or '').strip()
    if u.startswith('https://') or u.startswith('http://') or u.startswith('/static/'):
        return u
    return fallback


@app.route('/api/admin/theme', methods=['POST', 'OPTIONS'])
@admin_required
def admin_save_theme():
    data = request.get_json(silent=True) or {}
    current = get_store_theme()

    store_name = str(data.get('store_name', current['store_name'])).strip()[:40] or 'KINGDOM TOPUP'
    logo_url = _safe_http_url(data.get('logo_url', current.get('logo_url', '')), current.get('logo_url', ''))
    support_url = _safe_http_url(data.get('support_url', current.get('support_url', '')), current.get('support_url', ''))

    raw_banners = data.get('banner_urls', current.get('banner_urls', []))
    if isinstance(raw_banners, str):
        raw_banners = [line.strip() for line in raw_banners.splitlines() if line.strip()]
    banner_urls = [u for u in (_safe_http_url(x, '') for x in (raw_banners or [])) if u][:5]
    if not banner_urls:
        banner_urls = current.get('banner_urls', DEFAULT_THEME['banner_urls'])

    primary = str(data.get('primary_color', current['primary_color'])).strip()
    accent = str(data.get('accent_color', current['accent_color'])).strip()
    bg_color = str(data.get('bg_color', current['bg_color'])).strip()

    hex_re = re.compile(r'^#[0-9a-fA-F]{6}$')
    if not hex_re.match(primary):
        primary = current['primary_color']
    if not hex_re.match(accent):
        accent = current['accent_color']
    if not hex_re.match(bg_color):
        bg_color = current['bg_color']

    try:
        grid_cols = int(data.get('grid_cols', current['grid_cols']))
    except (TypeError, ValueError):
        grid_cols = current['grid_cols']
    if grid_cols not in (2, 3, 4):
        grid_cols = 3

    show_banner = bool(data.get('show_banner', current['show_banner']))

    updated = {
        'store_name': store_name,
        'logo_url': logo_url,
        'banner_urls': banner_urls,
        'support_url': support_url,
        'primary_color': primary,
        'accent_color': accent,
        'bg_color': bg_color,
        'grid_cols': grid_cols,
        'show_banner': show_banner,
    }
    with get_db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('theme', ?)",
            (json.dumps(updated),),
        )
    return jsonify({'ok': True, 'theme': updated})


@app.route('/api/admin/export-csv', methods=['GET'])
@admin_required
def admin_export_csv():
    init_db()
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM payments ORDER BY created_at DESC').fetchall()
    output = io.StringIO()
    output.write('\ufeff')
    writer = csv.writer(output)
    writer.writerow([
        'Date', 'Transaction ID', 'Game', 'Player ID', 'Zone ID',
        'Item', 'Promo Code', 'Discount', 'Sell Amount', 'Cost', 'Profit',
        'Payment Status', 'Fulfillment Mode', 'Fulfillment Status',
    ])
    for r in rows:
        dt_str = datetime.fromtimestamp(r['created_at'], ICT_TIMEZONE).strftime('%Y-%m-%d %H:%M:%S')
        writer.writerow([
            dt_str, r['transaction_id'], r['game'], r['player_id'], r['zone_id'],
            r['item_name'], r['promo_code'], f"{r['discount_amount']:.2f}",
            f"{r['amount']:.2f}", f"{r['cost_amount']:.2f}", f"{r['profit_amount']:.2f}",
            r['status'], r['fulfillment_mode'], r['fulfillment_status'],
        ])
    return Response(
        output.getvalue(),
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': 'attachment; filename=orders_report.csv'},
    )


@app.route('/api/admin/change-password', methods=['POST', 'OPTIONS'])
@admin_required
def admin_change_password():
    data = request.get_json(silent=True) or {}
    current_pw = str(data.get('current_password', ''))
    new_pw = str(data.get('new_password', ''))
    username = session.get('admin_user') or os.getenv('ADMIN_USERNAME', 'admin')

    if not verify_admin_credentials(username, current_pw):
        return jsonify({'error': 'Current password is incorrect'}), 400
    if len(new_pw) < 6:
        return jsonify({'error': 'New password must be at least 6 characters'}), 400

    pw_hash = generate_password_hash(new_pw)
    with get_db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('admin_password_hash', ?)",
            (pw_hash,),
        )
    return jsonify({'ok': True})


@app.route('/api/admin/test-telegram', methods=['POST', 'OPTIONS'])
@admin_required
def admin_test_telegram():
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN', 'YOUR_TELEGRAM_BOT_TOKEN_HERE')
    chat_id = os.getenv('TELEGRAM_CHAT_ID', 'YOUR_TELEGRAM_CHAT_ID_HERE')
    if (
        not bot_token
        or not chat_id
        or bot_token == 'YOUR_TELEGRAM_BOT_TOKEN_HERE'
        or chat_id == 'YOUR_TELEGRAM_CHAT_ID_HERE'
    ):
        return jsonify({
            'ok': False,
            'error': 'Telegram Bot Token / Chat ID are not configured in .env yet.'
        }), 400
    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            json={'chat_id': chat_id, 'text': '✅ Test Alert from your Diamond Store Admin Panel!'},
            timeout=10,
        )
        resp.raise_for_status()
        return jsonify({'ok': True, 'message': 'Test message sent to Telegram!'})
    except requests.RequestException as e:
        return jsonify({'ok': False, 'error': f'Telegram error: {e}'}), 502


@app.route('/api/admin/promos', methods=['POST', 'OPTIONS'])
@admin_required
def admin_create_promo():
    data = request.get_json(silent=True) or {}
    code = re.sub(r'[^A-Za-z0-9_-]', '', str(data.get('code', '')).strip().upper())[:24]
    discount_type = str(data.get('discount_type', 'percent')).strip().lower()
    if not code or discount_type not in ('percent', 'fixed'):
        return jsonify({'error': 'Valid code and discount_type (percent/fixed) required'}), 400
    try:
        discount_value = round(float(data.get('discount_value')), 2)
        max_uses = int(data.get('max_uses', 0) or 0)
        if discount_value <= 0 or (discount_type == 'percent' and discount_value > 90) or max_uses < 0:
            raise ValueError('Invalid discount value')
    except (TypeError, ValueError):
        return jsonify({'error': 'Invalid discount value (percent 1-90 or positive fixed USD)'}), 400

    with get_db() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO promo_codes (code, discount_type, discount_value, active, uses, max_uses, created_at)
            VALUES (?, ?, ?, 1, 0, ?, ?)
            """,
            (code, discount_type, discount_value, max_uses, time.time()),
        )
    return jsonify({'ok': True, 'code': code})


@app.route('/api/admin/promos/<code>/toggle', methods=['POST', 'OPTIONS'])
@admin_required
def admin_toggle_promo(code):
    with get_db() as conn:
        row = conn.execute('SELECT active FROM promo_codes WHERE code = ?', (code.upper(),)).fetchone()
        if not row:
            return jsonify({'error': 'Promo not found'}), 404
        new_active = 0 if row['active'] else 1
        conn.execute('UPDATE promo_codes SET active = ? WHERE code = ?', (new_active, code.upper()))
    return jsonify({'ok': True, 'active': bool(new_active)})


@app.route('/api/admin/promos/<code>', methods=['DELETE', 'OPTIONS'])
@admin_required
def admin_delete_promo(code):
    with get_db() as conn:
        conn.execute('DELETE FROM promo_codes WHERE code = ?', (code.upper(),))
    return jsonify({'ok': True})


@app.route('/api/admin/packages/<slug>', methods=['GET', 'OPTIONS'])
@admin_required
def admin_get_packages(slug):
    slug_clean = slug.lower()
    if slug_clean not in GAMES:
        return jsonify({'error': 'Game not found'}), 404
    mode = get_effective_fulfillment_mode()
    overrides = get_package_overrides(mode, slug_clean)
    pkgs = get_mode_packages(slug_clean, mode, overrides=overrides)
    return jsonify({'slug': slug_clean, 'mode': mode, 'packages': pkgs['popular'] + pkgs['all']})


@app.route('/api/admin/packages/save', methods=['POST', 'OPTIONS'])
@admin_required
def admin_save_package():
    data = request.get_json(silent=True) or {}
    slug = str(data.get('slug', '')).strip().lower()
    item_code = str(data.get('item_code', '')).strip()
    mode = get_effective_fulfillment_mode()
    if slug not in GAMES or not get_package_for_mode(slug, item_code, mode):
        return jsonify({'error': 'Invalid game or package'}), 400
    try:
        sell_price = round(float(data.get('sell_price')), 2)
        cost_price = round(float(data.get('cost_price')), 2)
        if sell_price <= 0 or cost_price < 0:
            raise ValueError('Invalid prices')
    except (TypeError, ValueError):
        return jsonify({'error': 'Invalid sell_price or cost_price'}), 400

    with get_db() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO package_overrides (mode, slug, item_code, sell_price, cost_price)
            VALUES (?, ?, ?, ?, ?)
            """,
            (mode, slug, item_code, sell_price, cost_price),
        )
    return jsonify({'ok': True, 'sell_price': sell_price, 'cost_price': cost_price})


@app.route('/api/admin/expenses', methods=['POST', 'OPTIONS'])
@admin_required
def admin_add_expense():
    data = request.get_json(silent=True) or {}
    title = str(data.get('title', '')).strip()[:100]
    category = str(data.get('category', 'Top-Up Capital')).strip()[:40] or 'Top-Up Capital'
    try:
        amount = round(float(data.get('amount')), 2)
        if not title or amount <= 0:
            raise ValueError('Invalid expense')
    except (TypeError, ValueError):
        return jsonify({'error': 'Title and positive amount are required'}), 400

    with get_db() as conn:
        cur = conn.execute(
            'INSERT INTO expenses (title, amount, category, created_at) VALUES (?, ?, ?, ?)',
            (title, amount, category, time.time()),
        )
    return jsonify({'ok': True, 'id': cur.lastrowid})


@app.route('/api/admin/expenses/<int:exp_id>', methods=['DELETE', 'OPTIONS'])
@admin_required
def admin_delete_expense(exp_id):
    with get_db() as conn:
        conn.execute('DELETE FROM expenses WHERE id = ?', (exp_id,))
    return jsonify({'ok': True})


@app.route('/api/admin/orders/<md5_hash>/done', methods=['POST', 'OPTIONS'])
@admin_required
def admin_mark_order_done(md5_hash):
    init_db()
    with get_db() as conn:
        cur = conn.execute(
            """
            UPDATE payments
            SET fulfillment_status = 'MANUAL_DONE',
                fulfillment_note = 'Completed manually by admin',
                error_message = ''
            WHERE md5_hash = ? AND status = 'PAID'
            """,
            (md5_hash,),
        )
        if cur.rowcount == 0:
            return jsonify({'error': 'Paid order not found'}), 404
    return jsonify({'ok': True, 'fulfillment_status': 'MANUAL_DONE'})


@app.route('/api/admin/orders/<md5_hash>/error', methods=['POST', 'OPTIONS'])
@admin_required
def admin_mark_order_error(md5_hash):
    data = request.get_json(silent=True) or {}
    note = str(data.get('note', 'Order failed / refunded by admin')).strip()[:200] or 'Order failed / refunded by admin'
    init_db()
    with get_db() as conn:
        cur = conn.execute(
            """
            UPDATE payments
            SET fulfillment_status = 'ORDER_ERROR',
                fulfillment_note = ?,
                error_message = ?
            WHERE md5_hash = ?
            """,
            (note, note, md5_hash),
        )
        if cur.rowcount == 0:
            return jsonify({'error': 'Order not found'}), 404
    return jsonify({'ok': True, 'fulfillment_status': 'ORDER_ERROR', 'note': note})


@app.route('/api/admin/orders/<md5_hash>/retry', methods=['POST', 'OPTIONS'])
@admin_required
def admin_retry_auto_order(md5_hash):
    if get_effective_fulfillment_mode() != 'auto':
        return jsonify({'error': 'Retry API is only available in Auto mode'}), 400
    init_db()
    with get_db() as conn:
        row = conn.execute('SELECT * FROM payments WHERE md5_hash = ? AND status = ?', (md5_hash, 'PAID')).fetchone()
    if not row:
        return jsonify({'error': 'Paid order not found'}), 404
    payment_data = dict(row)
    f_status, note = fulfill_auto(payment_data)
    err_msg = note if f_status == 'AUTO_FAILED_FALLBACK' else ''
    with get_db() as conn:
        conn.execute(
            'UPDATE payments SET fulfillment_status = ?, fulfillment_note = ?, error_message = ? WHERE md5_hash = ?',
            (f_status, note, err_msg, md5_hash),
        )
    return jsonify({'ok': f_status == 'AUTO_SUCCESS', 'fulfillment_status': f_status, 'note': note})


@app.route('/sw.js', methods=['GET'])
def service_worker():
    """Serve PWA service worker from origin root scope."""
    resp = send_from_directory(app.static_folder, 'sw.js', mimetype='application/javascript')
    resp.headers['Cache-Control'] = 'no-cache'
    return resp


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    logger.info('Health check endpoint hit.')
    return jsonify({'status': 'healthy', 'timestamp': datetime.now(ICT_TIMEZONE).isoformat()})


if __name__ == '__main__':
    logger.info('Starting Diamond Store Backend...')
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
