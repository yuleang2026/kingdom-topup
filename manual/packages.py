"""Manual top-up packages & prices (fulfilled by seller via Telegram).

Edit prices here when you want to adjust Manual prices for customers
(usually slightly cheaper than Auto Instant API prices).
"""

import urllib.parse
import requests


def _svg_icon(label, bg1, bg2, accent='#fef3c7'):
    safe_label = label.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    font_size = 34 if len(label) <= 2 else (26 if len(label) <= 3 else 20)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="{bg1}"/>'
        f'<stop offset="100%" stop-color="{bg2}"/>'
        f'</linearGradient></defs>'
        f'<rect width="120" height="120" rx="26" fill="url(#g)"/>'
        f'<circle cx="60" cy="60" r="44" fill="none" stroke="{accent}" stroke-width="3" stroke-opacity="0.45"/>'
        f'<text x="60" y="68" text-anchor="middle" font-family="Arial,sans-serif" font-weight="800" '
        f'font-size="{font_size}" fill="#ffffff">{safe_label}</text>'
        f'</svg>'
    )
    return 'data:image/svg+xml;utf8,' + urllib.parse.quote(svg)


def _m_pkg(code, name, price, image, ticket=None, cost=None):
    item = {
        'code': code,
        'name': name,
        'price': price,
        'cost': cost if cost is not None else round(price * 0.88, 2),
        'image': image,
        'mode': 'manual',
    }
    if ticket:
        item['hasTicket'] = True
        item['ticketText'] = ticket
    return item


IMG_ML_WEEKLY = 'https://ik.imagekit.io/mk8c3kthv/Game%20Store/2025071406270252.png?updatedAt=1752449271833'
IMG_ML_STARLIGHT = 'https://ik.imagekit.io/mk8c3kthv/Game%20Store/starlight.jpg?updatedAt=1755820309611'
IMG_ML_SMALL = 'https://ik.imagekit.io/mk8c3kthv/Game%20Store/MLBB_1_20d1a04748.png?updatedAt=1755820373028'
IMG_ML_MED = 'https://ik.imagekit.io/mk8c3kthv/Game%20Store/MLBB_2_af5b57e78c.png?updatedAt=1755820658132'
IMG_ML_LARGE = 'https://ik.imagekit.io/mk8c3kthv/Game%20Store/diamond.jpg?updatedAt=1755819949008'

CURR_DIAMOND = IMG_ML_MED
CURR_PASS = IMG_ML_WEEKLY
CURR_TOKENS = IMG_ML_SMALL
CURR_UC = IMG_ML_MED
CURR_ROBUX = IMG_ML_LARGE
CURR_CRYSTAL = IMG_ML_LARGE
CURR_VP = IMG_ML_MED
CURR_CP = IMG_ML_SMALL
CURR_GOLD = IMG_ML_MED
CURR_GEMS = IMG_ML_SMALL
CURR_WC = IMG_ML_MED

MANUAL_PACKAGES = {
    'mobile-legends': {
        'popular': [
            _m_pkg('Weekly3', 'Weekly3', 4.20, IMG_ML_WEEKLY, 'FULL TICKET🎫'),
            _m_pkg('275', '275 Diamonds', 3.59, IMG_ML_MED, 'FULL TICKET🎫'),
            _m_pkg('343', '343 Diamonds', 4.45, IMG_ML_MED, 'FULL TICKET🎫'),
            _m_pkg('429', '429 Diamonds', 5.55, IMG_ML_MED, 'FULL TICKET🎫'),
            _m_pkg('3688', '3688 Diamonds', 45.50, IMG_ML_LARGE, 'Skin Collector⏰'),
            _m_pkg('5532', '5532 Diamonds', 68.00, IMG_ML_LARGE, 'Skin Collector🍜'),
        ],
        'all': [
            _m_pkg('Weekly', 'Weekly', 1.39, IMG_ML_WEEKLY, 'បាន80💎 ភ្លាមៗ!'),
            _m_pkg('Weekly2', 'Weekly2', 2.78, IMG_ML_WEEKLY, 'បាន 160💎 ភ្លាមៗ!'),
            _m_pkg('Weekly4', 'Weekly4', 5.60, IMG_ML_WEEKLY, 'បាន 320💎 ភ្លាមៗ!'),
            _m_pkg('Weekly5', 'Weekly5', 7.00, IMG_ML_WEEKLY, 'បាន 400💎 ភ្លាមៗ!'),
            _m_pkg('Twilight', 'Twilight', 7.80, IMG_ML_STARLIGHT, 'Miya Special🌸'),
            _m_pkg('50x2', '50x2', 0.80, IMG_ML_MED, 'ដាក់បានតែម្ដងទេ'),
            _m_pkg('150x2', '150x2', 2.29, IMG_ML_MED, 'ដាក់បានតែម្ដងទេ'),
            _m_pkg('250x2', '250x2', 3.59, IMG_ML_MED, 'ដាក់បានតែម្ដងទេ'),
            _m_pkg('500x2', '500x2', 7.10, IMG_ML_LARGE, 'ដាក់បានតែម្ដងទេ'),
            _m_pkg('11', '11 Diamonds', 0.23, IMG_ML_SMALL),
            _m_pkg('22', '22 Diamonds', 0.42, IMG_ML_SMALL),
            _m_pkg('56', '56 Diamonds', 0.80, IMG_ML_SMALL),
            _m_pkg('86', '86 Diamonds', 1.18, IMG_ML_SMALL),
            _m_pkg('112', '112 Diamonds', 1.65, IMG_ML_MED),
            _m_pkg('172', '172 Diamonds', 2.29, IMG_ML_MED),
            _m_pkg('257', '257 Diamonds', 3.39, IMG_ML_MED),
            _m_pkg('514', '514 Diamonds', 6.75, IMG_ML_MED),
            _m_pkg('600', '600 Diamonds', 7.80, IMG_ML_MED),
            _m_pkg('706', '706 Diamonds', 8.99, IMG_ML_MED),
            _m_pkg('792', '792 Diamonds', 10.05, IMG_ML_MED),
            _m_pkg('878', '878 Diamonds', 11.20, IMG_ML_MED),
            _m_pkg('963', '963 Diamonds', 12.20, IMG_ML_MED),
            _m_pkg('1049', '1049 Diamonds', 13.40, IMG_ML_LARGE),
            _m_pkg('1135', '1135 Diamonds', 14.40, IMG_ML_LARGE),
            _m_pkg('1220', '1220 Diamonds', 15.65, IMG_ML_LARGE),
            _m_pkg('1412', '1412 Diamonds', 17.99, IMG_ML_LARGE),
            _m_pkg('1584', '1584 Diamonds', 20.30, IMG_ML_LARGE),
            _m_pkg('1755', '1755 Diamonds', 22.30, IMG_ML_LARGE),
            _m_pkg('2195', '2195 Diamonds', 27.90, IMG_ML_LARGE),
            _m_pkg('2901', '2901 Diamonds', 36.50, IMG_ML_LARGE),
            _m_pkg('4390', '4390 Diamonds', 54.90, IMG_ML_LARGE),
            _m_pkg('9288', '9288 Diamonds', 112.00, IMG_ML_LARGE),
            _m_pkg('10700', '10700 Diamonds', 132.00, IMG_ML_LARGE),
        ],
    },
    'free-fire': {
        'popular': [
            _m_pkg('FF_WEEKLY', 'Weekly Membership', 1.42, CURR_PASS, 'HOT🔥'),
            _m_pkg('FF_MONTHLY', 'Monthly Membership', 7.25, CURR_PASS, 'BEST VALUE⭐'),
            _m_pkg('FF_LEVELUP', 'Level Up Pass', 2.40, CURR_PASS, 'BONUS💎'),
        ],
        'all': [
            _m_pkg('100', '100 Diamonds', 0.90, CURR_DIAMOND),
            _m_pkg('210', '210 Diamonds', 1.82, CURR_DIAMOND),
            _m_pkg('310', '310 Diamonds', 2.70, CURR_DIAMOND),
            _m_pkg('520', '520 Diamonds', 4.50, CURR_DIAMOND),
            _m_pkg('1060', '1060 Diamonds', 8.95, CURR_DIAMOND),
            _m_pkg('2180', '2180 Diamonds', 18.00, CURR_DIAMOND),
            _m_pkg('5600', '5600 Diamonds', 45.00, CURR_DIAMOND),
        ],
    },
    'honor-of-kings': {
        'popular': [
            _m_pkg('HOK_WEEKLY', 'Weekly Card', 0.95, CURR_PASS, 'POPULAR🔥'),
            _m_pkg('HOK_WEEKLY_PLUS', 'Weekly Card Plus', 2.69, CURR_PASS, 'BEST VALUE⭐'),
        ],
        'all': [
            _m_pkg('16', '16 Tokens', 0.24, CURR_TOKENS),
            _m_pkg('80', '80 Tokens', 0.95, CURR_TOKENS),
            _m_pkg('240', '240 Tokens', 2.79, CURR_TOKENS),
            _m_pkg('400', '400 Tokens', 4.60, CURR_TOKENS),
            _m_pkg('560', '560 Tokens', 6.30, CURR_TOKENS),
            _m_pkg('830', '830 Tokens', 9.25, CURR_TOKENS),
            _m_pkg('1245', '1245 Tokens', 13.80, CURR_TOKENS),
            _m_pkg('2508', '2508 Tokens', 27.30, CURR_TOKENS),
            _m_pkg('4180', '4180 Tokens', 45.50, CURR_TOKENS),
            _m_pkg('8360', '8360 Tokens', 90.00, CURR_TOKENS),
        ],
    },
    'pubg-mobile': {
        'popular': [
            _m_pkg('PUBG_RP', 'Royale Pass Pack', 9.75, CURR_PASS, 'SEASON PASS🎫'),
            _m_pkg('PUBG_ELITE_PLUS', 'Elite Pass Plus', 23.90, CURR_PASS, 'ELITE⭐'),
        ],
        'all': [
            _m_pkg('60', '60 UC', 0.90, CURR_UC),
            _m_pkg('325', '325 UC', 4.50, CURR_UC),
            _m_pkg('660', '660 UC', 8.95, CURR_UC),
            _m_pkg('1800', '1800 UC', 22.50, CURR_UC),
            _m_pkg('3850', '3850 UC', 45.00, CURR_UC),
            _m_pkg('8100', '8100 UC', 90.00, CURR_UC),
        ],
    },
    'magic-chess': {
        'popular': [
            _m_pkg('MCGG_WEEKLY', 'Weekly Pass', 1.39, CURR_PASS, 'HOT🔥'),
            _m_pkg('275', '275 Diamonds', 3.59, CURR_DIAMOND, 'POPULAR⭐'),
        ],
        'all': [
            _m_pkg('55', '55 Diamonds', 0.80, CURR_DIAMOND),
            _m_pkg('165', '165 Diamonds', 2.29, CURR_DIAMOND),
            _m_pkg('565', '565 Diamonds', 7.30, CURR_DIAMOND),
            _m_pkg('1155', '1155 Diamonds', 14.50, CURR_DIAMOND),
            _m_pkg('1765', '1765 Diamonds', 22.20, CURR_DIAMOND),
            _m_pkg('2975', '2975 Diamonds', 36.80, CURR_DIAMOND),
            _m_pkg('6000', '6000 Diamonds', 72.50, CURR_DIAMOND),
        ],
    },
    'roblox': {
        'popular': [
            _m_pkg('400', '400 Robux', 4.85, CURR_ROBUX, 'FAST⚡'),
            _m_pkg('800', '800 Robux', 9.25, CURR_ROBUX, 'POPULAR⭐'),
        ],
        'all': [
            _m_pkg('80', '80 Robux', 1.10, CURR_ROBUX),
            _m_pkg('1700', '1700 Robux', 19.00, CURR_ROBUX),
            _m_pkg('4500', '4500 Robux', 47.00, CURR_ROBUX),
            _m_pkg('10000', '10000 Robux', 94.00, CURR_ROBUX),
            _m_pkg('ROBLOX_GC10', 'Gift Card $10', 9.80, CURR_PASS),
            _m_pkg('ROBLOX_GC25', 'Gift Card $25', 24.50, CURR_PASS),
        ],
    },
    'genshin-impact': {
        'popular': [
            _m_pkg('WELKIN', 'Welkin Moon', 4.35, CURR_PASS, 'BEST VALUE🌙'),
            _m_pkg('WELKIN_X2', 'Welkin Moon x2', 8.65, CURR_PASS, '60 DAYS🌙'),
        ],
        'all': [
            _m_pkg('60', '60 Genesis Crystals', 0.90, CURR_CRYSTAL),
            _m_pkg('330', '330 Genesis Crystals', 4.35, CURR_CRYSTAL),
            _m_pkg('1090', '1090 Genesis Crystals', 13.50, CURR_CRYSTAL),
            _m_pkg('2240', '2240 Genesis Crystals', 27.80, CURR_CRYSTAL),
            _m_pkg('3880', '3880 Genesis Crystals', 45.50, CURR_CRYSTAL),
            _m_pkg('8080', '8080 Genesis Crystals', 90.00, CURR_CRYSTAL),
        ],
    },
    'valorant': {
        'popular': [
            _m_pkg('VALO_BP', 'Battle Pass Pack', 9.75, CURR_PASS, 'PASS🎫'),
            _m_pkg('1000', '1000 VP', 9.25, CURR_VP, 'HOT🔥'),
        ],
        'all': [
            _m_pkg('475', '475 VP', 4.60, CURR_VP),
            _m_pkg('2050', '2050 VP', 18.40, CURR_VP),
            _m_pkg('3650', '3650 VP', 32.80, CURR_VP),
            _m_pkg('5350', '5350 VP', 47.00, CURR_VP),
            _m_pkg('11000', '11000 VP', 93.00, CURR_VP),
        ],
    },
    'call-of-duty': {
        'popular': [
            _m_pkg('CODM_BP', 'Battle Pass', 4.85, CURR_PASS, 'SEASON PASS🎫'),
            _m_pkg('420', '420 CP', 4.50, CURR_CP, 'HOT🔥'),
        ],
        'all': [
            _m_pkg('80', '80 CP', 0.95, CURR_CP),
            _m_pkg('880', '880 CP', 8.95, CURR_CP),
            _m_pkg('2400', '2400 CP', 22.50, CURR_CP),
            _m_pkg('5000', '5000 CP', 45.00, CURR_CP),
            _m_pkg('10800', '10800 CP', 90.00, CURR_CP),
        ],
    },
    'blood-strike': {
        'popular': [
            _m_pkg('BS_ELITE', 'Strike Pass Elite', 4.35, CURR_PASS, 'ELITE🎫'),
            _m_pkg('BS_PREMIUM', 'Strike Pass Premium', 9.25, CURR_PASS, 'PREMIUM⭐'),
        ],
        'all': [
            _m_pkg('105', '105 Gold', 0.90, CURR_GOLD),
            _m_pkg('320', '320 Gold', 2.70, CURR_GOLD),
            _m_pkg('540', '540 Gold', 4.50, CURR_GOLD),
            _m_pkg('1100', '1100 Gold', 8.95, CURR_GOLD),
            _m_pkg('2260', '2260 Gold', 18.00, CURR_GOLD),
            _m_pkg('5800', '5800 Gold', 45.00, CURR_GOLD),
        ],
    },
    'clash-of-clans': {
        'popular': [
            _m_pkg('COC_GOLD', 'Gold Pass', 6.30, CURR_PASS, 'SEASON PASS🎫'),
            _m_pkg('COC_EVENT', 'Event Pass', 4.60, CURR_PASS, 'EVENT⭐'),
        ],
        'all': [
            _m_pkg('80', '80 Gems', 0.95, CURR_GEMS),
            _m_pkg('500', '500 Gems', 4.60, CURR_GEMS),
            _m_pkg('1200', '1200 Gems', 9.25, CURR_GEMS),
            _m_pkg('2500', '2500 Gems', 18.40, CURR_GEMS),
            _m_pkg('6500', '6500 Gems', 45.50, CURR_GEMS),
            _m_pkg('14000', '14000 Gems', 90.00, CURR_GEMS),
        ],
    },
    'wild-rift': {
        'popular': [
            _m_pkg('WR_PASS', 'Wild Pass', 5.30, CURR_PASS, 'WILD PASS🎫'),
            _m_pkg('1000', '1000 Wild Cores', 9.25, CURR_WC, 'HOT🔥'),
        ],
        'all': [
            _m_pkg('425', '425 Wild Cores', 4.35, CURR_WC),
            _m_pkg('1850', '1850 Wild Cores', 18.00, CURR_WC),
            _m_pkg('3275', '3275 Wild Cores', 31.20, CURR_WC),
            _m_pkg('4800', '4800 Wild Cores', 45.00, CURR_WC),
            _m_pkg('10000', '10000 Wild Cores', 90.00, CURR_WC),
        ],
    },
    'ea-fc-mobile': {
        'popular': [
            _m_pkg('FC_PASS', 'Star Pass', 9.25, CURR_PASS, 'STAR PASS⭐'),
            _m_pkg('1050', '1050 FC Points', 9.25, CURR_GOLD, 'HOT🔥'),
        ],
        'all': [
            _m_pkg('100', '100 FC Points', 0.95, CURR_GOLD),
            _m_pkg('520', '520 FC Points', 4.60, CURR_GOLD),
            _m_pkg('2200', '2200 FC Points', 18.50, CURR_GOLD),
            _m_pkg('5750', '5750 FC Points', 45.50, CURR_GOLD),
            _m_pkg('12000', '12000 FC Points', 90.00, CURR_GOLD),
        ],
    },
    'delta-force': {
        'popular': [
            _m_pkg('DF_PASS', 'Genesis Pass', 6.50, CURR_PASS, 'SEASON PASS🎫'),
            _m_pkg('420', '420 Delta Coins', 4.60, CURR_GOLD, 'HOT🔥'),
        ],
        'all': [
            _m_pkg('60', '60 Delta Coins', 0.95, CURR_GOLD),
            _m_pkg('300', '300 Delta Coins', 4.50, CURR_GOLD),
            _m_pkg('980', '980 Delta Coins', 13.80, CURR_GOLD),
            _m_pkg('1980', '1980 Delta Coins', 27.50, CURR_GOLD),
            _m_pkg('3280', '3280 Delta Coins', 45.50, CURR_GOLD),
            _m_pkg('6480', '6480 Delta Coins', 89.00, CURR_GOLD),
        ],
    },
    'efootball': {
        'popular': [
            _m_pkg('1040', '1040 eFootball Coins', 9.25, CURR_GOLD, 'BEST VALUE💎'),
            _m_pkg('2130', '2130 eFootball Coins', 18.40, CURR_GOLD, 'HOT🔥'),
        ],
        'all': [
            _m_pkg('130', '130 eFootball Coins', 0.95, CURR_GOLD),
            _m_pkg('300', '300 eFootball Coins', 2.75, CURR_GOLD),
            _m_pkg('550', '550 eFootball Coins', 4.60, CURR_GOLD),
            _m_pkg('3250', '3250 eFootball Coins', 27.50, CURR_GOLD),
            _m_pkg('5700', '5700 eFootball Coins', 45.50, CURR_GOLD),
        ],
    },
    'honkai-star-rail': {
        'popular': [
            _m_pkg('HSR_PASS', 'Express Supply Pass', 4.45, CURR_PASS, '30 DAYS🌙'),
            _m_pkg('1980', '1980 Oneiric Shards', 27.50, CURR_CRYSTAL, 'BONUS💎'),
        ],
        'all': [
            _m_pkg('60', '60 Oneiric Shards', 0.95, CURR_CRYSTAL),
            _m_pkg('300', '300+30 Oneiric Shards', 4.45, CURR_CRYSTAL),
            _m_pkg('980', '980+110 Oneiric Shards', 13.80, CURR_CRYSTAL),
            _m_pkg('3280', '3280+600 Oneiric Shards', 45.50, CURR_CRYSTAL),
            _m_pkg('6480', '6480+1600 Oneiric Shards', 88.00, CURR_CRYSTAL),
        ],
    },
    'wuthering-waves': {
        'popular': [
            _m_pkg('WUWA_PASS', 'Lunite Subscription', 4.45, CURR_PASS, '30 DAYS🌙'),
            _m_pkg('1980', '1980 Lunites', 27.50, CURR_CRYSTAL, 'HOT🔥'),
        ],
        'all': [
            _m_pkg('60', '60 Lunites', 0.95, CURR_CRYSTAL),
            _m_pkg('300', '300 Lunites', 4.45, CURR_CRYSTAL),
            _m_pkg('980', '980 Lunites', 13.80, CURR_CRYSTAL),
            _m_pkg('3280', '3280 Lunites', 45.50, CURR_CRYSTAL),
            _m_pkg('6480', '6480 Lunites', 88.00, CURR_CRYSTAL),
        ],
    },
    'zenless-zone-zero': {
        'popular': [
            _m_pkg('ZZZ_PASS', 'Inter-Knot Membership', 4.45, CURR_PASS, '30 DAYS🌙'),
            _m_pkg('1980', '1980 Monochrome', 27.50, CURR_CRYSTAL, 'HOT🔥'),
        ],
        'all': [
            _m_pkg('60', '60 Monochrome', 0.95, CURR_CRYSTAL),
            _m_pkg('300', '300 Monochrome', 4.45, CURR_CRYSTAL),
            _m_pkg('980', '980 Monochrome', 13.80, CURR_CRYSTAL),
            _m_pkg('3280', '3280 Monochrome', 45.50, CURR_CRYSTAL),
            _m_pkg('6480', '6480 Monochrome', 88.00, CURR_CRYSTAL),
        ],
    },
    '8-ball-pool': {
        'popular': [
            _m_pkg('8BP_PRO', 'Pool Pass', 4.60, CURR_PASS, 'POOL PASS🎱'),
            _m_pkg('250_CASH', '250 Cash', 4.60, CURR_GOLD, 'HOT🔥'),
        ],
        'all': [
            _m_pkg('50_CASH', '50 Cash', 1.85, CURR_GOLD),
            _m_pkg('120_CASH', '120 Cash', 3.60, CURR_GOLD),
            _m_pkg('550_CASH', '550 Cash', 9.25, CURR_GOLD),
            _m_pkg('1250_CASH', '1250 Cash', 18.40, CURR_GOLD),
        ],
    },
    'arena-breakout': {
        'popular': [
            _m_pkg('AB_PASS', 'Battle Pass', 4.60, CURR_PASS, 'PASS🎫'),
            _m_pkg('635', '635 Bonds', 9.25, CURR_GOLD, 'HOT🔥'),
        ],
        'all': [
            _m_pkg('60', '60 Bonds', 0.95, CURR_GOLD),
            _m_pkg('310', '310 Bonds', 4.60, CURR_GOLD),
            _m_pkg('1280', '1280 Bonds', 18.40, CURR_GOLD),
            _m_pkg('3250', '3250 Bonds', 45.50, CURR_GOLD),
            _m_pkg('6550', '6550 Bonds', 89.00, CURR_GOLD),
        ],
    },
    'roblox-gift-card': {
        'popular': [
            _m_pkg('RGC_10', '$10 Roblox Gift Card', 10.20, CURR_ROBUX, 'HOT🔥'),
            _m_pkg('RGC_25', '$25 Roblox Gift Card', 25.00, CURR_ROBUX, 'POPULAR⭐'),
        ],
        'all': [
            _m_pkg('RGC_5', '$5 Roblox Gift Card', 5.20, CURR_ROBUX),
            _m_pkg('RGC_50', '$50 Roblox Gift Card', 49.50, CURR_ROBUX),
            _m_pkg('RGC_100', '$100 Roblox Gift Card', 98.00, CURR_ROBUX),
        ],
    },
    'telegram-premium': {
        'popular': [
            _m_pkg('TG_3M', 'Premium 3 Months', 12.50, CURR_PASS, 'POPULAR⭐'),
            _m_pkg('TG_12M', 'Premium 12 Months', 32.00, CURR_PASS, 'BEST VALUE💎'),
        ],
        'all': [
            _m_pkg('TG_1M', 'Premium 1 Month', 4.80, CURR_PASS),
            _m_pkg('TG_6M', 'Premium 6 Months', 18.50, CURR_PASS),
            _m_pkg('TG_100S', '100 Telegram Stars', 2.20, CURR_GOLD),
            _m_pkg('TG_500S', '500 Telegram Stars', 9.90, CURR_GOLD),
            _m_pkg('TG_1000S', '1000 Telegram Stars', 19.20, CURR_GOLD),
        ],
    },
    'steam-wallet': {
        'popular': [
            _m_pkg('STM_10', '$10 Steam Wallet', 10.30, CURR_PASS, 'HOT🔥'),
            _m_pkg('STM_20', '$20 Steam Wallet', 20.40, CURR_PASS, 'POPULAR⭐'),
        ],
        'all': [
            _m_pkg('STM_5', '$5 Steam Wallet', 5.25, CURR_PASS),
            _m_pkg('STM_50', '$50 Steam Wallet', 50.00, CURR_PASS),
            _m_pkg('STM_100', '$100 Steam Wallet', 99.00, CURR_PASS),
        ],
    },
    'google-play': {
        'popular': [
            _m_pkg('GP_10', '$10 Google Play (US)', 10.40, CURR_PASS, 'HOT🔥'),
            _m_pkg('GP_25', '$25 Google Play (US)', 25.50, CURR_PASS, 'POPULAR⭐'),
        ],
        'all': [
            _m_pkg('GP_5', '$5 Google Play (US)', 5.30, CURR_PASS),
            _m_pkg('GP_15', '$15 Google Play (US)', 15.50, CURR_PASS),
            _m_pkg('GP_50', '$50 Google Play (US)', 50.50, CURR_PASS),
        ],
    },
}
