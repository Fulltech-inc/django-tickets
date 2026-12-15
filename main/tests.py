from datetime import date, datetime
from unittest import mock

from django.test import TestCase
from django.utils import timezone

from .models import Ticket
from .report_filters import apply_date_range, resolve_date_range


class ResolveDateRangeTests(TestCase):
    def setUp(self):
        patcher = mock.patch('main.report_filters.timezone.localdate', return_value=date(2026, 12, 15))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_all_time_with_no_dates(self):
        self.assertEqual(resolve_date_range('all', '', ''), ('all', None, None))

    def test_presets_are_inclusive_of_today(self):
        self.assertEqual(resolve_date_range('today', '', ''), ('today', date(2026, 12, 15), date(2026, 12, 15)))
        self.assertEqual(resolve_date_range('week', '', ''), ('week', date(2026, 12, 9), date(2026, 12, 15)))
        self.assertEqual(resolve_date_range('month', '', ''), ('month', date(2026, 11, 16), date(2026, 12, 15)))

    def test_custom_dates_are_used(self):
        self.assertEqual(
            resolve_date_range('custom', '2026-10-01', '2026-10-31'),
            ('custom', date(2026, 10, 1), date(2026, 10, 31)),
        )

    def test_typed_dates_used_when_filter_is_all(self):
        self.assertEqual(
            resolve_date_range('all', '2026-10-01', '2026-10-31'),
            ('custom', date(2026, 10, 1), date(2026, 10, 31)),
        )

    def test_single_date(self):
        self.assertEqual(resolve_date_range('custom', '2026-10-01', ''), ('custom', date(2026, 10, 1), None))
        self.assertEqual(resolve_date_range(None, None, '2026-10-31'), ('custom', None, date(2026, 10, 31)))

    def test_reversed_dates_are_swapped(self):
        self.assertEqual(
            resolve_date_range('custom', '2026-10-31', '2026-10-01'),
            ('custom', date(2026, 10, 1), date(2026, 10, 31)),
        )

    def test_invalid_dates_are_ignored(self):
        self.assertEqual(resolve_date_range('custom', '2026-02-30', 'nonsense'), ('all', None, None))


class ApplyDateRangeTests(TestCase):
    def setUp(self):
        tz = timezone.get_current_timezone()
        for day in (1, 10, 20):
            t = Ticket.objects.create(title=f'Ticket {day}')
            Ticket.objects.filter(pk=t.pk).update(created=datetime(2026, 10, day, 12, 0, tzinfo=tz))
        # 00:30 local time on 21 Oct is still 20 Oct in UTC
        t = Ticket.objects.create(title='Just after local midnight')
        Ticket.objects.filter(pk=t.pk).update(created=datetime(2026, 10, 21, 0, 30, tzinfo=tz))

    def titles(self, start, end):
        return set(apply_date_range(Ticket.objects.all(), start, end).values_list('title', flat=True))

    def test_both_dates_inclusive(self):
        self.assertEqual(self.titles(date(2026, 10, 1), date(2026, 10, 10)), {'Ticket 1', 'Ticket 10'})

    def test_start_only(self):
        self.assertEqual(self.titles(date(2026, 10, 10), None),
                         {'Ticket 10', 'Ticket 20', 'Just after local midnight'})

    def test_end_only(self):
        self.assertEqual(self.titles(None, date(2026, 10, 10)), {'Ticket 1', 'Ticket 10'})

    def test_dates_use_local_time(self):
        self.assertEqual(self.titles(date(2026, 10, 21), date(2026, 10, 21)), {'Just after local midnight'})

    def test_no_dates_returns_everything(self):
        self.assertEqual(len(self.titles(None, None)), 4)
