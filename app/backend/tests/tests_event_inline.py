from datetime import date, time

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from backend.models.event import Event, EventSeries


class EventInlineAdminTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            username="admin",
            email="admin@example.test",
            password="test",
        )
        self.series = EventSeries.objects.create(event_name="Testreihe")
        self.client.force_login(self.admin)
        self.change_url = reverse(
            "admin:backend_eventseries_change", args=[self.series.pk]
        )

    def series_form_data(self):
        # The admin form submits a hidden initial for callable model defaults.
        return {
            "event_name": self.series.event_name,
            "event_type": self.series.event_type,
            "event_description": "",
            "event_press": "",
            "event_fee": "",
            "event_set-TOTAL_FORMS": "1",
            "event_set-INITIAL_FORMS": "0",
            "event_set-MIN_NUM_FORMS": "0",
            "event_set-MAX_NUM_FORMS": "1000",
            "event_set-0-event_id": "",
            "event_set-0-subtitle": "",
            "event_set-0-date": "",
            "event_set-0-start_time": "",
            "event_set-0-admission_time": "",
            "event_set-0-duration": "",
            "event_set-0-location": "",
            "event_set-0-comment": "",
            "initial-event_set-0-start_time": "2026-12-29 11:55:27+00:00",
            "_save": "Speichern",
        }

    def test_empty_event_inline_form_does_not_block_saving_series(self):
        data = self.series_form_data()
        data["event_name"] = "Testreihe neu"

        response = self.client.post(self.change_url, data)

        self.assertRedirects(
            response, reverse("admin:backend_eventseries_changelist")
        )
        self.series.refresh_from_db()
        self.assertEqual(self.series.event_name, "Testreihe neu")
        self.assertFalse(Event.objects.filter(series=self.series).exists())

    def test_new_event_inline_form_is_saved(self):
        data = self.series_form_data()
        data.update(
            {
                "event_name": "Testreihe mit Veranstaltung",
                "event_set-0-subtitle": "Testevent",
                "event_set-0-date": "29.12.2026",
                "event_set-0-start_time": "20:00",
            }
        )

        response = self.client.post(self.change_url, data)

        self.assertRedirects(
            response, reverse("admin:backend_eventseries_changelist")
        )
        self.series.refresh_from_db()
        self.assertEqual(self.series.event_name, "Testreihe mit Veranstaltung")
        event = Event.objects.get(series=self.series)
        self.assertEqual(event.subtitle, "Testevent")
        self.assertEqual(event.date, date(2026, 12, 29))
        self.assertEqual(event.start_time, time(20, 0))

    def test_existing_event_and_empty_extra_form_do_not_block_saving_series(self):
        event = Event.objects.create(
            series=self.series,
            date=date(2026, 12, 29),
            start_time=time(20, 0),
            subtitle="Testevent",
        )
        data = self.series_form_data()
        data.update(
            {
                "event_name": "Testreihe neu",
                "event_set-TOTAL_FORMS": "2",
                "event_set-INITIAL_FORMS": "1",
                "event_set-0-event_id": str(event.pk),
                "event_set-0-subtitle": "Testevent",
                "event_set-0-date": "29.12.2026",
                "event_set-0-start_time": "20:00",
                "event_set-1-event_id": "",
                "event_set-1-subtitle": "",
                "event_set-1-date": "",
                "event_set-1-start_time": "",
                "event_set-1-admission_time": "",
                "event_set-1-duration": "",
                "event_set-1-location": "",
                "event_set-1-comment": "",
                "initial-event_set-1-start_time": "2026-12-29 11:55:27+00:00",
            }
        )

        response = self.client.post(self.change_url, data)

        self.assertRedirects(
            response, reverse("admin:backend_eventseries_changelist")
        )
        self.series.refresh_from_db()
        self.assertEqual(self.series.event_name, "Testreihe neu")
        self.assertEqual(Event.objects.filter(series=self.series).count(), 1)
