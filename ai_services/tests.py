from unittest.mock import patch
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.conf import settings

from courses.models import Category, Course
from enrollments.models import Enrollment

from .models import StudentDoubt
from .services import AIServiceError, answer_student_doubt


class StudentDoubtServiceTests(TestCase):
    @patch('ai_services.services.ollama.Client')
    def test_answer_uses_the_requested_llama_model_and_configured_host(self, client_class):
        client = client_class.return_value
        client.chat.return_value = SimpleNamespace(
            message=SimpleNamespace(content='Try breaking the problem into smaller steps.')
        )

        answer = answer_student_doubt('How do I approach this problem?')

        self.assertEqual(answer, 'Try breaking the problem into smaller steps.')
        client_class.assert_called_once_with(host=settings.OLLAMA_BASE_URL)
        client.chat.assert_called_once()
        self.assertEqual(client.chat.call_args.kwargs['model'], 'llama3.2:1b')


class StudentDoubtTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.student = user_model.objects.create_user(
            username='doubt-student',
            email='doubt-student@example.com',
            password='test-password',
            role=user_model.Role.STUDENT,
        )
        instructor = user_model.objects.create_user(
            username='doubt-instructor',
            email='doubt-instructor@example.com',
            password='test-password',
            role=user_model.Role.INSTRUCTOR,
        )
        category = Category.objects.create(name='Study Skills')
        self.course = Course.objects.create(
            title='Study Skills',
            instructor=instructor,
            category=category,
            status=Course.Status.PUBLISHED,
        )
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_login(self.student)

    @patch('ai_services.views.answer_student_doubt', return_value='A clear explanation.')
    def test_student_can_ask_a_course_question_and_view_saved_answer(self, answer_doubt):
        response = self.client.post(reverse('student_doubt_clearance'), {
            'course': str(self.course.id),
            'question': 'How should I plan my study time?',
        })

        doubt = StudentDoubt.objects.get(student=self.student)
        self.assertRedirects(response, reverse('student_doubt_clearance'))
        self.assertEqual(doubt.course, self.course)
        self.assertEqual(doubt.answer, 'A clear explanation.')
        answer_doubt.assert_called_once()

        response = self.client.get(reverse('student_doubt_clearance'))
        self.assertContains(response, 'How should I plan my study time?')
        self.assertContains(response, 'A clear explanation.')

    @patch(
        'ai_services.views.answer_student_doubt',
        side_effect=AIServiceError('Ollama is unavailable.'),
    )
    def test_ollama_failure_is_reported_without_saving_an_empty_answer(self, answer_doubt):
        response = self.client.post(reverse('student_doubt_clearance'), {
            'course': '',
            'question': 'What is spaced repetition?',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ollama is unavailable.')
        self.assertFalse(StudentDoubt.objects.exists())
        answer_doubt.assert_called_once()

    def test_student_cannot_select_a_course_they_are_not_enrolled_in(self):
        other_course = Course.objects.create(
            title='Private course',
            instructor=self.course.instructor,
            category=self.course.category,
            status=Course.Status.PUBLISHED,
        )

        with patch('ai_services.views.answer_student_doubt') as answer_doubt:
            response = self.client.post(reverse('student_doubt_clearance'), {
                'course': str(other_course.id),
                'question': 'Explain this course.',
            })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(StudentDoubt.objects.exists())
        answer_doubt.assert_not_called()

    def test_student_can_submit_feedback_for_their_answer(self):
        doubt = StudentDoubt.objects.create(
            student=self.student,
            course=self.course,
            question='How should I revise?',
            answer='Review your notes regularly.',
        )

        response = self.client.post(
            reverse('student_doubt_feedback', args=[doubt.id]),
            {'feedback': StudentDoubt.Feedback.HELPFUL, 'comment': 'The example helped.'},
        )

        doubt.refresh_from_db()
        self.assertRedirects(response, reverse('student_doubt_clearance'))
        self.assertEqual(doubt.feedback, StudentDoubt.Feedback.HELPFUL)
        self.assertEqual(doubt.feedback_comment, 'The example helped.')

    def test_student_cannot_submit_feedback_for_another_students_answer(self):
        other_student = get_user_model().objects.create_user(
            username='another-student',
            email='another-student@example.com',
            password='test-password',
            role=get_user_model().Role.STUDENT,
        )
        doubt = StudentDoubt.objects.create(
            student=other_student,
            course=self.course,
            question='Private question',
            answer='Private response',
        )

        response = self.client.post(
            reverse('student_doubt_feedback', args=[doubt.id]),
            {'feedback': StudentDoubt.Feedback.HELPFUL},
        )

        self.assertEqual(response.status_code, 404)
        doubt.refresh_from_db()
        self.assertEqual(doubt.feedback, '')
