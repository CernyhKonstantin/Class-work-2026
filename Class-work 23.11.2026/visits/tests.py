from django.test import TestCase
from django.urls import reverse
from .views import VISIT_COOKIE_NAME

class VisitCookieTests(TestCase):
    def test_first_visit_message_and_cookie(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Вітаємо! Це ваш перший візит")
        self.assertEqual(response.cookies[VISIT_COOKIE_NAME].value, "1")

    def test_second_visit_shows_one_previous_visit(self):
        self.client.get(reverse("home"))
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Кількість ваших попередніх відвідувань: 1")
        self.assertEqual(response.cookies[VISIT_COOKIE_NAME].value, "2")

    def test_third_visit_shows_two_previous_visits(self):
        self.client.get(reverse("home"))
        self.client.get(reverse("home"))
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Кількість ваших попередніх відвідувань: 2")

    def test_invalid_cookie_does_not_crash(self):
        self.client.cookies[VISIT_COOKIE_NAME] = "not-a-number"
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.cookies[VISIT_COOKIE_NAME].value, "1")
