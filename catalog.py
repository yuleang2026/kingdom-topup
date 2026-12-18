"""Shared game metadata, ID validation, and package lookup across manual/ and auto/."""

import re

from auto.packages import AUTO_PACKAGES
from manual.packages import MANUAL_PACKAGES, _svg_icon

GAMES = {
    'mobile-legends': {
        'slug': 'mobile-legends',
        'code': 'ML',
        'name': 'Mobile Legends',
        'subtitle_kh': 'ទិញពេជ្រ Mobile Legends ក្នុងតម្លៃសមរម្យ! តាមរយះអាយឌី ID និង Zone ID របស់អ្នក',
        'icon': 'https://ik.imagekit.io/mk8c3kthv/Game%20Store/2025071307374292.png?updatedAt=1752367155931',
        'currency_unit': 'Diamonds',
        'id_label': 'Player ID',
        'id_placeholder': 'Player ID (e.g. 12345678)',
        'id_type': 'numeric',
        'needs_zone': True,
        'zone_label': 'Zone ID',
        'zone_placeholder': 'Zone ID (e.g. 1234)',
        'nickname_api': 'ml',
    },
    'free-fire': {
        'slug': 'free-fire',
        'code': 'FF',
        'name': 'Free Fire',
        'subtitle_kh': 'ទិញពេជ្រ Free Fire រហ័ស និងសុវត្ថិភាព! ដោយគ្រាន់តែបញ្ចូល Player ID របស់អ្នក',
        'icon': 'https://ik.imagekit.io/mk8c3kthv/Game%20Store/2025071307464134.png?updatedAt=1752367646287',
        'currency_unit': 'Diamonds',
        'id_label': 'Player ID',
        'id_placeholder': 'Player ID (e.g. 1234567890)',
        'id_type': 'numeric',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': 'ff',
    },
    'honor-of-kings': {
        'slug': 'honor-of-kings',
        'code': 'HOK',
        'name': 'Honor of Kings',
        'subtitle_kh': 'បញ្ចូល Tokens ហ្គេម Honor of Kings ក្នុងតម្លៃសមរម្យ តាមរយះ Player ID របស់អ្នក',
        'icon': 'https://ik.imagekit.io/mk8c3kthv/Game%20Store/honor-of-kings-1755065798000.png?updatedAt=1755790534511',
        'currency_unit': 'Tokens',
        'id_label': 'Player ID',
        'id_placeholder': 'Player ID (UID)',
        'id_type': 'numeric',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'pubg-mobile': {
        'slug': 'pubg-mobile',
        'code': 'PUBG',
        'name': 'PUBG Mobile',
        'subtitle_kh': 'ទិញ UC សម្រាប់ PUBG Mobile Global ដោយគ្រាន់តែបញ្ចូល Character ID របស់អ្នក',
        'icon': 'https://ik.imagekit.io/mk8c3kthv/Game%20Store/unnamed.png?updatedAt=1758709442396',
        'currency_unit': 'UC',
        'id_label': 'Character ID',
        'id_placeholder': 'Character ID (e.g. 5123456789)',
        'id_type': 'numeric',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'magic-chess': {
        'slug': 'magic-chess',
        'code': 'MCGG',
        'name': 'Magic Chess Go Go',
        'subtitle_kh': 'ទិញពេជ្រ Magic Chess Go Go តាមរយះ Player ID និង Zone ID របស់អ្នក',
        'icon': 'https://ik.imagekit.io/mk8c3kthv/Game%20Store/download%20(1).jpeg?updatedAt=1757577318735',
        'currency_unit': 'Diamonds',
        'id_label': 'Player ID',
        'id_placeholder': 'Player ID (e.g. 12345678)',
        'id_type': 'numeric',
        'needs_zone': True,
        'zone_label': 'Zone ID',
        'zone_placeholder': 'Zone ID (e.g. 1234)',
        'nickname_api': None,
    },
    'roblox': {
        'slug': 'roblox',
        'code': 'ROBLOX',
        'name': 'Roblox',
        'subtitle_kh': 'ទិញ Robux និង Gift Card សម្រាប់ Roblox ដោយបញ្ចូលឈ្មោះគណនី (Username) របស់អ្នក',
        'icon': 'https://ik.imagekit.io/mk8c3kthv/Game%20Store/Roblox_Logo.png?updatedAt=1757578413085',
        'currency_unit': 'Robux',
        'id_label': 'Roblox Username',
        'id_placeholder': 'Username (e.g. CoolGamer_99)',
        'id_type': 'username',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'genshin-impact': {
        'slug': 'genshin-impact',
        'code': 'GENSHIN',
        'name': 'Genshin Impact',
        'subtitle_kh': 'បញ្ចូល Genesis Crystals និង Welkin Moon តាមរយះ UID និង Server របស់អ្នក',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/15/9e/b1/159eb1a7-fc58-2b43-b330-c5e619a77e2d/AppIcon-0-0-1x_U007epad-0-1-85-220.png/512x512bb.jpg',
        'currency_unit': 'Genesis Crystals',
        'id_label': 'UID',
        'id_placeholder': 'Genshin UID (e.g. 812345678)',
        'id_type': 'numeric',
        'needs_zone': True,
        'zone_label': 'Server',
        'zone_placeholder': 'Select Server',
        'zone_options': ['Asia', 'America', 'Europe', 'TW,HK,MO'],
        'nickname_api': None,
    },
    'valorant': {
        'slug': 'valorant',
        'code': 'VALO',
        'name': 'Valorant',
        'subtitle_kh': 'ទិញ Valorant Points (VP) រហ័ស និងសុវត្ថិភាព តាមរយះ Riot ID (Name#TAG)',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/05/b1/d2/05b1d27f-c628-8f4f-41d4-a019829f50d7/Prod_AppIcon-0-0-1x_U007ephone-0-1-0-sRGB-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'VP',
        'id_label': 'Riot ID (Name#TAG)',
        'id_placeholder': 'Riot ID (e.g. ProPlayer#1234)',
        'id_type': 'riot_id',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'call-of-duty': {
        'slug': 'call-of-duty',
        'code': 'CODM',
        'name': 'Call of Duty Mobile',
        'subtitle_kh': 'បញ្ចូល CP ហ្គេម Call of Duty Mobile ដោយប្រើ Player ID (OpenID) របស់អ្នក',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/2d/4c/30/2d4c300d-738d-a754-60aa-5e75e22f1e1a/AppIcon-0-0-1x_U007emarketing-0-10-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'CP',
        'id_label': 'Player ID',
        'id_placeholder': 'Player ID (e.g. 681234567890)',
        'id_type': 'numeric',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'blood-strike': {
        'slug': 'blood-strike',
        'code': 'BLOODSTRIKE',
        'name': 'Blood Strike',
        'subtitle_kh': 'ទិញ Gold និង Strike Pass សម្រាប់ Blood Strike តាមរយះ Player ID របស់អ្នក',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/2b/ec/3e/2bec3ee7-7ca2-824d-507a-2c0385858a76/AppIcon-0-0-1x_U007emarketing-0-11-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'Gold',
        'id_label': 'Player ID',
        'id_placeholder': 'Player ID (e.g. 123456789)',
        'id_type': 'numeric',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'clash-of-clans': {
        'slug': 'clash-of-clans',
        'code': 'COC',
        'name': 'Clash of Clans',
        'subtitle_kh': 'ទិញ Gems និង Gold Pass សម្រាប់ Clash of Clans តាមរយះ Player Tag (#...)',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/c9/48/98/c94898de-ecfb-6e18-2803-c1631566eab1/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'Gems',
        'id_label': 'Player Tag',
        'id_placeholder': 'Player Tag (e.g. #2PP89ABC)',
        'id_type': 'tag',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'wild-rift': {
        'slug': 'wild-rift',
        'code': 'WR',
        'name': 'LoL: Wild Rift',
        'subtitle_kh': 'ទិញ Wild Cores សម្រាប់ League of Legends: Wild Rift តាមរយះ Riot ID (Name#TAG)',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/4c/10/e5/4c10e5d1-2fbb-48f2-0851-49d5c0b30ee9/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'Wild Cores',
        'id_label': 'Riot ID (Name#TAG)',
        'id_placeholder': 'Riot ID (e.g. Summoner#SEA)',
        'id_type': 'riot_id',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'ea-fc-mobile': {
        'slug': 'ea-fc-mobile',
        'code': 'FCMOBILE',
        'name': 'EA FC Mobile',
        'subtitle_kh': 'ទិញ FC Points និង Silver សម្រាប់ EA SPORTS FC Mobile តាមរយះ Player UID របស់អ្នក',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/bf/c1/ae/bfc1ae78-4a0e-13ff-de0e-a3d998e782c4/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'FC Points',
        'id_label': 'Player UID',
        'id_placeholder': 'Player UID (e.g. 1234567890123)',
        'id_type': 'numeric',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'delta-force': {
        'slug': 'delta-force',
        'code': 'DELTAFORCE',
        'name': 'Delta Force',
        'subtitle_kh': 'បញ្ចូល Delta Coins សម្រាប់ Delta Force Mobile ដោយប្រើ Player ID របស់អ្នក',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/55/f9/6a/55f96ae1-f8b1-ffe5-0ae2-123c3da1979e/AppIcon-1x_U007emarketing-0-8-0-85-220-0.png/512x512bb.jpg',
        'currency_unit': 'Delta Coins',
        'id_label': 'Player ID',
        'id_placeholder': 'Player ID (e.g. 1234567890)',
        'id_type': 'numeric',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'efootball': {
        'slug': 'efootball',
        'code': 'EFOOTBALL',
        'name': 'eFootball™',
        'subtitle_kh': 'ទិញ eFootball™ Coins រហ័ស និងសុវត្ថិភាព តាមរយះ User ID របស់អ្នក',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/08/ff/fc/08fffca4-d71d-9130-a64a-d1a96e47af79/PesMobile-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'eFootball Coins',
        'id_label': 'User ID',
        'id_placeholder': 'User ID (e.g. 123456789)',
        'id_type': 'numeric',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'honkai-star-rail': {
        'slug': 'honkai-star-rail',
        'code': 'HSR',
        'name': 'Honkai: Star Rail',
        'subtitle_kh': 'បញ្ចូល Oneiric Shards និង Express Supply Pass តាមរយះ UID និង Server របស់អ្នក',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/b9/19/0a/b9190ac1-9dfc-6d88-5ac4-96dd4e6d6ff4/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'Oneiric Shards',
        'id_label': 'UID',
        'id_placeholder': 'Star Rail UID (e.g. 801234567)',
        'id_type': 'numeric',
        'needs_zone': True,
        'zone_label': 'Server',
        'zone_placeholder': 'Select Server',
        'zone_options': ['Asia', 'America', 'Europe', 'TW,HK,MO'],
        'nickname_api': None,
    },
    'wuthering-waves': {
        'slug': 'wuthering-waves',
        'code': 'WUWA',
        'name': 'Wuthering Waves',
        'subtitle_kh': 'ទិញ Lunites និង Lunite Subscription តាមរយះ User ID និង Server របស់អ្នក',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/b8/62/ab/b862abcb-4318-da1a-ba70-e273ebdec210/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'Lunites',
        'id_label': 'User ID',
        'id_placeholder': 'WuWa User ID (e.g. 901234567)',
        'id_type': 'numeric',
        'needs_zone': True,
        'zone_label': 'Server',
        'zone_placeholder': 'Select Server',
        'zone_options': ['SEA', 'Asia', 'America', 'Europe', 'HMT'],
        'nickname_api': None,
    },
    'zenless-zone-zero': {
        'slug': 'zenless-zone-zero',
        'code': 'ZZZ',
        'name': 'Zenless Zone Zero',
        'subtitle_kh': 'បញ្ចូល Monochrome និង Inter-Knot Membership តាមរយះ UID និង Server របស់អ្នក',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/ee/ae/db/eeaedbac-7857-3798-b6ff-de536ff16c77/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'Monochrome',
        'id_label': 'UID',
        'id_placeholder': 'ZZZ UID (e.g. 1301234567)',
        'id_type': 'numeric',
        'needs_zone': True,
        'zone_label': 'Server',
        'zone_placeholder': 'Select Server',
        'zone_options': ['Asia', 'America', 'Europe', 'TW,HK,MO'],
        'nickname_api': None,
    },
    '8-ball-pool': {
        'slug': '8-ball-pool',
        'code': '8BALL',
        'name': '8 Ball Pool',
        'subtitle_kh': 'ទិញ Cash និង Coins សម្រាប់ 8 Ball Pool ដោយបញ្ចូល Unique ID របស់អ្នក',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/fa/8f/ec/fa8fec19-3556-8f90-eb74-9f02b3b92215/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'Cash',
        'id_label': 'Unique ID',
        'id_placeholder': 'Unique ID (e.g. 1234567890)',
        'id_type': 'numeric',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'arena-breakout': {
        'slug': 'arena-breakout',
        'code': 'ARENABREAKOUT',
        'name': 'Arena Breakout',
        'subtitle_kh': 'ទិញ Bonds សម្រាប់ Arena Breakout ដោយគ្រាន់តែបញ្ចូល Player ID របស់អ្នក',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/f7/7b/16/f77b16b9-53a4-2234-dbbc-42b3596a2fc9/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'Bonds',
        'id_label': 'Player ID',
        'id_placeholder': 'Player ID (e.g. 1234567890)',
        'id_type': 'numeric',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'roblox-gift-card': {
        'slug': 'roblox-gift-card',
        'code': 'ROBLOX_GC',
        'name': 'Roblox Gift Card',
        'subtitle_kh': 'ទិញកូដកាត Roblox Gift Card (Global) ដោយបញ្ចូល Telegram @Username ឬ Email សម្រាប់ទទួលកូដ',
        'icon': 'https://ik.imagekit.io/mk8c3kthv/Game%20Store/Roblox_Logo.png?updatedAt=1757578413085',
        'currency_unit': 'Gift Card',
        'id_label': 'Telegram / Email',
        'id_placeholder': '@username or email@gmail.com',
        'id_type': 'contact',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'telegram-premium': {
        'slug': 'telegram-premium',
        'code': 'TELEGRAM',
        'name': 'Telegram Premium',
        'subtitle_kh': 'ទិញ Telegram Premium និង Stars ដោយបញ្ចូល @Username របស់អ្នក (មិនបាច់ចូលគណនី)',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/86/65/85/866585fb-bc8a-cdfd-df18-759409d68938/Telegram-0-0-1x_U007epad-0-1-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'Premium / Stars',
        'id_label': 'Telegram @Username',
        'id_placeholder': '@username (e.g. @sokha_kh)',
        'id_type': 'contact',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'steam-wallet': {
        'slug': 'steam-wallet',
        'code': 'STEAM',
        'name': 'Steam Wallet Code',
        'subtitle_kh': 'ទិញកូដ Steam Wallet (USD) ដោយបញ្ចូល Telegram @Username ឬ Email សម្រាប់ទទួលកូដ',
        'icon': 'https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/4a/ce/ad/4acead91-1501-5579-85c8-b68fdc6e5616/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg',
        'currency_unit': 'Wallet Code',
        'id_label': 'Telegram / Email',
        'id_placeholder': '@username or email@gmail.com',
        'id_type': 'contact',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
    'google-play': {
        'slug': 'google-play',
        'code': 'GOOGLEPLAY',
        'name': 'Google Play Card',
        'subtitle_kh': 'ទិញកូដ Google Play Gift Card (US) ដោយបញ្ចូល Telegram @Username ឬ Email សម្រាប់ទទួលកូដ',
        'icon': '/static/google-play-card.svg',
        'currency_unit': 'Gift Card',
        'id_label': 'Telegram / Email',
        'id_placeholder': '@username or email@gmail.com',
        'id_type': 'contact',
        'needs_zone': False,
        'zone_label': '',
        'zone_placeholder': '',
        'nickname_api': None,
    },
}

GAMES_BY_CODE = {cfg['code']: cfg for cfg in GAMES.values()}


def get_mode_packages(slug, mode, overrides=None):
    """Return {'popular': [...], 'all': [...]} for either 'manual' or 'auto' mode with optional DB price overrides."""
    source = AUTO_PACKAGES if mode == 'auto' else MANUAL_PACKAGES
    bucket = source.get(slug, {'popular': [], 'all': []})
    if not overrides:
        return bucket

    def _apply(pkgs):
        out = []
        for p in pkgs:
            ov = overrides.get(p['code'])
            if ov:
                out.append({**p, 'price': ov['sell_price'], 'cost': ov['cost_price']})
            else:
                out.append(dict(p))
        return out

    return {'popular': _apply(bucket['popular']), 'all': _apply(bucket['all'])}


def get_package_for_mode(slug, item_code, mode, overrides=None):
    """Look up an authoritative package inside manual/ or auto/ by mode."""
    bucket = get_mode_packages(slug, mode, overrides=overrides)
    for pkg in bucket['popular'] + bucket['all']:
        if pkg['code'] == item_code:
            return pkg
    return None


def get_game_catalog_for_client(slug, active_mode='manual', overrides=None):
    """Build the game payload containing ONLY the currently active mode's packages."""
    cfg = GAMES.get(slug)
    if not cfg:
        return None
    mode = 'auto' if active_mode == 'auto' else 'manual'
    mode_pkgs = get_mode_packages(slug, mode, overrides=overrides)
    return {
        **cfg,
        'active_mode': mode,
        'popular_packages': mode_pkgs['popular'],
        'packages': mode_pkgs['all'],
    }


def validate_player_input(game_cfg, player_id, zone_id):
    """Validate player_id and zone_id according to the game's ID rules."""
    id_type = game_cfg['id_type']
    if id_type == 'numeric':
        if not player_id.isdigit() or not (4 <= len(player_id) <= 20):
            return False, None, f"Invalid {game_cfg['id_label']} (must be 4-20 digits)"
    elif id_type == 'username':
        if not re.fullmatch(r'[A-Za-z0-9_]{3,24}', player_id):
            return False, None, f"Invalid {game_cfg['id_label']} (3-24 letters, numbers, or _)"
    elif id_type == 'riot_id':
        if not re.fullmatch(r'[^`*\[\]\r\n]{2,24}#[A-Za-z0-9]{2,8}', player_id):
            return False, None, f"Invalid {game_cfg['id_label']} (must look like Name#TAG)"
    elif id_type == 'tag':
        if not re.fullmatch(r'#?[A-Za-z0-9]{4,16}', player_id):
            return False, None, f"Invalid {game_cfg['id_label']} (must look like #2PP89ABC)"
    elif id_type == 'contact':
        if not re.fullmatch(r'[A-Za-z0-9_.@+-]{3,64}', player_id):
            return False, None, f"Invalid {game_cfg['id_label']} (enter valid @username or email)"

    if game_cfg['needs_zone']:
        zone_options = game_cfg.get('zone_options')
        if zone_options:
            if zone_id not in zone_options:
                return False, None, f"Invalid {game_cfg['zone_label']}"
        elif not zone_id.isdigit() or not (2 <= len(zone_id) <= 10):
            return False, None, f"Invalid {game_cfg['zone_label']} (must be 2-10 digits)"
        return True, zone_id, None

    return True, '', None
