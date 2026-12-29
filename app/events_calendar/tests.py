from datetime import date, datetime, time, timezone
from unittest.mock import patch

from django.test import RequestFactory, TestCase
from django.utils.timezone import override

from backend.models.event import Event, EventSeries
from backend.models.user import User
from events_calendar.forms import EventForm
from events_calendar.views import event


class EventDateTests(TestCase):
    def setUp(self):
        self.series = EventSeries.objects.create(event_name='Concert')
        self.concert = Event.objects.create(
            series=self.series, date=date(2024, 2, 29), start_time=time(19, 30)
        )

    def get_form(self, event_id=None):
        request = RequestFactory().get('/')
        request.user = User(is_staff=True)
        with patch('events_calendar.views.render') as render:
            event(request, event_id)
        return render.call_args.kwargs['context']['form']

    def test_edit_picker_shows_saved_date(self):
        field = str(self.get_form(self.concert.pk)['date'])
        self.assertIn('type="date"', field)
        self.assertIn('value="2024-02-29"', field)

    @override('Europe/Berlin')
    def test_new_picker_uses_local_date(self):
        instant = datetime(2024, 2, 28, 23, 30, tzinfo=timezone.utc)
        with patch('django.utils.timezone.now', return_value=instant):
            self.assertIn('value="2024-02-29"', str(self.get_form()['date']))

    def test_picker_and_legacy_dates_can_be_saved(self):
        for value, day in (('2024-03-01', 1), ('02.03.2024', 2)):
            with self.subTest(value=value):
                form = EventForm({
                    'series': self.series.pk, 'date': value, 'start_time': '19:30',
                }, instance=self.concert)
                self.assertTrue(form.is_valid(), form.errors)
                form.save()
                self.concert.refresh_from_db()
                self.assertEqual(self.concert.date, date(2024, 3, day))
