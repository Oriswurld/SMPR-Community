# core/membership.py
# Plans, periods and price maths for the membership pages.
# Edit PLANS / PERIODS here. Nothing in this file touches the database.

import calendar

# ---- Plans (prices are per month, in naira) -------------------------------
PLANS = [
    {
        'key': 'rookie',
        'name': 'Rookie',
        'tagline': 'Everything you need to belong.',
        'monthly': 15000,
        'featured': False,
        'flag': '',
        'features': [
            'Full member dashboard',
            '1 free event pass per month',
            'Join polls, nominations and discussions',
            'Gallery and community access',
        ],
    },
    {
        'key': 'elite',
        'name': 'Elite',
        'tagline': 'The full SMPR experience.',
        'monthly': 25000,
        'featured': True,
        'flag': 'Top tier',
        'features': [
            'Free and Discounts on SMPR Merch',
            '2 or more free event passes per month',
            'Priority booking on events',
            'Elite badge on your profile',
            'Early word on new announcements',
            'Bring a guest to selected events',
        ],
    },
]

# ---- Billing periods and their discount (percent off the monthly price) ----
PERIODS = [
    {'key': 'm1',  'months': 1,  'label': '1 month',  'discount': 0},
    {'key': 'm3',  'months': 3,  'label': '3 months', 'discount': 5},
    {'key': 'm12', 'months': 12, 'label': '1 year',   'discount': 15},
]


def money(n):
    return f'{int(n):,}'


def nice_date(d):
    # no %-d here: that format code does not work on Windows
    return f'{d:%B} {d.day}, {d.year}'


def add_months(d, months):
    y, m = divmod(d.month - 1 + months, 12)
    year, month = d.year + y, m + 1
    last = calendar.monthrange(year, month)[1]
    return d.replace(year=year, month=month, day=min(d.day, last))


def billed_cycle(months):
    if months == 1:
        return 'every month'
    if months == 12:
        return 'once a year'
    return f'every {months} months'


def price_table(currency, checkout_url):
    """Every plan with a price block for each billing period."""
    plans = []
    for plan in PLANS:
        prices = {}
        for per in PERIODS:
            original = plan['monthly'] * per['months']
            total = round(original * (100 - per['discount']) / 100)
            per_month = round(total / per['months'])
            saved = original - total
            prices[per['key']] = {
                'months': per['months'],
                'discount': per['discount'],
                'total_display': money(total),
                'original_display': money(original),
                'saved_display': money(saved),
                'per_month_display': money(per_month),
                'was_display': money(plan['monthly']) if per['discount'] else '',
                'total': total,
                'per_month': per_month,
                'billed_amount': f'{currency}{money(total)}',
                'billed_cycle': billed_cycle(per['months']),
                'save_text': f"You save {currency}{money(saved)}" if saved else '',
                'checkout_url': f"{checkout_url}?plan={plan['key']}&period={per['key']}",
            }
        plans.append({**plan, 'prices': prices, 'default': prices['m1']})
    return plans


def status_copy(status, expires_display):
    if status == 'active':
        text = (f'Your membership runs until {expires_display}.'
                if expires_display else 'Your membership has no end date.')
        return "You're an active member.", text
    if status == 'expired':
        return 'Your membership has ended.', 'Renew below to get back into events, polls and the community.'
    if status == 'suspended':
        return 'Your membership is on hold.', 'An admin has paused it. Use the mail button at the bottom right to sort it out.'
    return 'Pick a plan to get started.', 'Choose a plan below. Your membership starts once your payment is confirmed.'