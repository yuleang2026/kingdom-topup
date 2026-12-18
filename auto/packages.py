"""Auto Instant API packages & prices (delivered automatically via supplier API).

Edit prices here when you want to adjust Auto Instant prices for customers
(usually slightly higher than Manual prices for 2-second instant delivery).
"""

from manual.packages import (
    CURR_DIAMOND,
    CURR_GOLD,
    CURR_PASS,
    CURR_TOKENS,
    CURR_UC,
    IMG_ML_LARGE,
    IMG_ML_MED,
    IMG_ML_SMALL,
    IMG_ML_WEEKLY,
)


def _a_pkg(code, name, price, image, ticket=None, supplier_code=None, cost=None):
    item = {
        'code': code,
        'name': name,
        'price': price,
        'cost': cost if cost is not None else round(price * 0.90, 2),
        'image': image,
        'mode': 'auto',
        'supplier_code': supplier_code or code,
    }
    if ticket:
        item['hasTicket'] = True
        item['ticketText'] = ticket
    return item


AUTO_PACKAGES = {
    'mobile-legends': {
        'popular': [
            _a_pkg('Weekly3', 'Weekly3', 4.40, IMG_ML_WEEKLY, 'INSTANT⚡'),
            _a_pkg('275', '275 Diamonds', 3.75, IMG_ML_MED, 'INSTANT⚡'),
            _a_pkg('343', '343 Diamonds', 4.65, IMG_ML_MED, 'INSTANT⚡'),
            _a_pkg('429', '429 Diamonds', 5.79, IMG_ML_MED, 'INSTANT⚡'),
        ],
        'all': [
            _a_pkg('Weekly', 'Weekly', 1.48, IMG_ML_WEEKLY, 'បាន80💎 ភ្លាមៗ!'),
            _a_pkg('Weekly2', 'Weekly2', 2.95, IMG_ML_WEEKLY, 'បាន 160💎 ភ្លាមៗ!'),
            _a_pkg('50x2', '50x2', 0.89, IMG_ML_MED, 'ដាក់បានតែម្ដងទេ'),
            _a_pkg('150x2', '150x2', 2.45, IMG_ML_MED, 'ដាក់បានតែម្ដងទេ'),
            _a_pkg('250x2', '250x2', 3.75, IMG_ML_MED, 'ដាក់បានតែម្ដងទេ'),
            _a_pkg('11', '11 Diamonds', 0.27, IMG_ML_SMALL),
            _a_pkg('22', '22 Diamonds', 0.48, IMG_ML_SMALL),
            _a_pkg('56', '56 Diamonds', 0.89, IMG_ML_SMALL),
            _a_pkg('86', '86 Diamonds', 1.25, IMG_ML_SMALL),
            _a_pkg('112', '112 Diamonds', 1.75, IMG_ML_MED),
            _a_pkg('172', '172 Diamonds', 2.40, IMG_ML_MED),
            _a_pkg('257', '257 Diamonds', 3.55, IMG_ML_MED),
            _a_pkg('514', '514 Diamonds', 6.99, IMG_ML_MED),
            _a_pkg('600', '600 Diamonds', 8.15, IMG_ML_MED),
            _a_pkg('706', '706 Diamonds', 9.35, IMG_ML_MED),
            _a_pkg('1049', '1049 Diamonds', 13.90, IMG_ML_LARGE),
        ],
    },
    'free-fire': {
        'popular': [
            _a_pkg('FF_WEEKLY', 'Weekly Membership', 1.52, CURR_PASS, 'INSTANT⚡'),
            _a_pkg('FF_MONTHLY', 'Monthly Membership', 7.60, CURR_PASS, 'INSTANT⚡'),
        ],
        'all': [
            _a_pkg('100', '100 Diamonds', 0.98, CURR_DIAMOND),
            _a_pkg('210', '210 Diamonds', 1.95, CURR_DIAMOND),
            _a_pkg('310', '310 Diamonds', 2.88, CURR_DIAMOND),
            _a_pkg('520', '520 Diamonds', 4.75, CURR_DIAMOND),
            _a_pkg('1060', '1060 Diamonds', 9.40, CURR_DIAMOND),
        ],
    },
    'magic-chess': {
        'popular': [
            _a_pkg('MCGG_WEEKLY', 'Weekly Pass', 1.48, CURR_PASS, 'INSTANT⚡'),
            _a_pkg('275', '275 Diamonds', 3.75, CURR_DIAMOND, 'INSTANT⚡'),
        ],
        'all': [
            _a_pkg('55', '55 Diamonds', 0.89, CURR_DIAMOND),
            _a_pkg('165', '165 Diamonds', 2.40, CURR_DIAMOND),
            _a_pkg('565', '565 Diamonds', 7.65, CURR_DIAMOND),
        ],
    },
    'blood-strike': {
        'popular': [
            _a_pkg('BS_ELITE', 'Strike Pass Elite', 4.59, CURR_PASS, 'INSTANT⚡'),
            _a_pkg('BS_PREMIUM', 'Strike Pass Premium', 9.65, CURR_PASS, 'INSTANT⚡'),
        ],
        'all': [
            _a_pkg('105', '105 Gold', 0.98, CURR_GOLD),
            _a_pkg('320', '320 Gold', 2.88, CURR_GOLD),
            _a_pkg('540', '540 Gold', 4.75, CURR_GOLD),
            _a_pkg('1100', '1100 Gold', 9.40, CURR_GOLD),
        ],
    },
    'pubg-mobile': {
        'popular': [
            _a_pkg('PUBG_RP', 'Royale Pass Pack', 10.20, CURR_PASS, 'INSTANT⚡'),
        ],
        'all': [
            _a_pkg('60', '60 UC', 0.98, CURR_UC),
            _a_pkg('325', '325 UC', 4.75, CURR_UC),
            _a_pkg('660', '660 UC', 9.40, CURR_UC),
        ],
    },
    'honor-of-kings': {
        'popular': [
            _a_pkg('HOK_WEEKLY', 'Weekly Card', 1.05, CURR_PASS, 'INSTANT⚡'),
        ],
        'all': [
            _a_pkg('80', '80 Tokens', 1.05, CURR_TOKENS),
            _a_pkg('240', '240 Tokens', 2.99, CURR_TOKENS),
            _a_pkg('400', '400 Tokens', 4.89, CURR_TOKENS),
        ],
    },
    'ea-fc-mobile': {
        'popular': [_a_pkg('1050', '1050 FC Points', 9.65, CURR_GOLD, 'INSTANT⚡')],
        'all': [
            _a_pkg('100', '100 FC Points', 1.05, CURR_GOLD),
            _a_pkg('520', '520 FC Points', 4.89, CURR_GOLD),
        ],
    },
    'delta-force': {
        'popular': [_a_pkg('420', '420 Delta Coins', 4.89, CURR_GOLD, 'INSTANT⚡')],
        'all': [
            _a_pkg('60', '60 Delta Coins', 1.05, CURR_GOLD),
            _a_pkg('300', '300 Delta Coins', 4.75, CURR_GOLD),
        ],
    },
    'efootball': {
        'popular': [_a_pkg('1040', '1040 eFootball Coins', 9.65, CURR_GOLD, 'INSTANT⚡')],
        'all': [
            _a_pkg('130', '130 eFootball Coins', 1.05, CURR_GOLD),
            _a_pkg('550', '550 eFootball Coins', 4.89, CURR_GOLD),
        ],
    },
    'honkai-star-rail': {
        'popular': [_a_pkg('HSR_PASS', 'Express Supply Pass', 4.70, CURR_PASS, 'INSTANT⚡')],
        'all': [
            _a_pkg('60', '60 Oneiric Shards', 1.05, CURR_GOLD),
            _a_pkg('300', '300+30 Oneiric Shards', 4.70, CURR_GOLD),
        ],
    },
    'wuthering-waves': {
        'popular': [_a_pkg('WUWA_PASS', 'Lunite Subscription', 4.70, CURR_PASS, 'INSTANT⚡')],
        'all': [
            _a_pkg('60', '60 Lunites', 1.05, CURR_GOLD),
            _a_pkg('300', '300 Lunites', 4.70, CURR_GOLD),
        ],
    },
    'zenless-zone-zero': {
        'popular': [_a_pkg('ZZZ_PASS', 'Inter-Knot Membership', 4.70, CURR_PASS, 'INSTANT⚡')],
        'all': [
            _a_pkg('60', '60 Monochrome', 1.05, CURR_GOLD),
            _a_pkg('300', '300 Monochrome', 4.70, CURR_GOLD),
        ],
    },
    '8-ball-pool': {
        'popular': [_a_pkg('250_CASH', '250 Cash', 4.89, CURR_GOLD, 'INSTANT⚡')],
        'all': [
            _a_pkg('50_CASH', '50 Cash', 1.95, CURR_GOLD),
            _a_pkg('120_CASH', '120 Cash', 3.80, CURR_GOLD),
        ],
    },
    'arena-breakout': {
        'popular': [_a_pkg('635', '635 Bonds', 9.65, CURR_GOLD, 'INSTANT⚡')],
        'all': [
            _a_pkg('60', '60 Bonds', 1.05, CURR_GOLD),
            _a_pkg('310', '310 Bonds', 4.89, CURR_GOLD),
        ],
    },
    'roblox-gift-card': {
        'popular': [_a_pkg('RGC_10', '$10 Roblox Gift Card', 10.50, CURR_GOLD, 'INSTANT⚡')],
        'all': [_a_pkg('RGC_5', '$5 Roblox Gift Card', 5.40, CURR_GOLD)],
    },
    'telegram-premium': {
        'popular': [_a_pkg('TG_3M', 'Premium 3 Months', 13.00, CURR_PASS, 'INSTANT⚡')],
        'all': [_a_pkg('TG_1M', 'Premium 1 Month', 5.00, CURR_PASS)],
    },
    'steam-wallet': {
        'popular': [_a_pkg('STM_10', '$10 Steam Wallet', 10.60, CURR_PASS, 'INSTANT⚡')],
        'all': [_a_pkg('STM_5', '$5 Steam Wallet', 5.50, CURR_PASS)],
    },
    'google-play': {
        'popular': [_a_pkg('GP_10', '$10 Google Play (US)', 10.70, CURR_PASS, 'INSTANT⚡')],
        'all': [_a_pkg('GP_5', '$5 Google Play (US)', 5.50, CURR_PASS)],
    },
}
