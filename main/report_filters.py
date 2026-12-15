"""Date range handling shared by the reports page and the Excel export."""
from datetime import timedelta

from django.utils import timezone
from django.utils.dateparse import parse_date

# Quick presets: number of days back from today (inclusive of today).
DATE_PRESETS = {
    'today': 0,
    'week': 6,    # last 7 days including today
    'month': 29,  # last 30 days including today
}


def _to_date(value):
    if not value:
        return None
    if isinstance(value, str):
        try:
            return parse_date(value.strip())
        except ValueError:
            return None
    return value


def resolve_date_range(date_filter, start_date, end_date):
    """Work out the (date_filter, start, end) to apply.

    - A quick preset ('today', 'week', 'month') wins and sets both dates.
    - Otherwise any typed dates are used; either one may be left empty.
    - 'Today' is the local (TIME_ZONE) date, not the UTC date.
    - If the start is after the end, the two are swapped.
    """
    date_filter = (date_filter or 'all').strip() or 'all'

    if date_filter in DATE_PRESETS:
        today = timezone.localdate()
        return date_filter, today - timedelta(days=DATE_PRESETS[date_filter]), today

    start = _to_date(start_date)
    end = _to_date(end_date)
    if start and end and start > end:
        start, end = end, start
    if start or end:
        date_filter = 'custom'
    else:
        date_filter = 'all'
    return date_filter, start, end


def apply_date_range(queryset, start, end, field='created'):
    if start:
        queryset = queryset.filter(**{f'{field}__date__gte': start})
    if end:
        queryset = queryset.filter(**{f'{field}__date__lte': end})
    return queryset
