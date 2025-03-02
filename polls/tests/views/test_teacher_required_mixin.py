from django.test import TestCase
from django.urls import reverse
from polls.models import User

class TeacherRequiredMixinTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
    ]

    def setUp(self):
        self.teacher = User.objects.get(pk=2)
        self.student = User.objects.get(pk=1)
        self.teacher_url = reverse("create_quiz")
        self.client.force_login(self.teacher)

    def test_teacher_access(self):
        response = self.client.get(self.teacher_url)
        self.assertEqual(response.status_code, 200)

    def test_student_access(self):
        self.client.force_login(self.student)
        response = self.client.get(self.teacher_url)
        self.assertEqual(response.status_code, 403)

    def test_anonymous_user_access(self):
        self.client.logout()
        response = self.client.get(self.teacher_url)
        self.assertRedirects(response, f'{reverse("login")}?next={self.teacher_url}')
