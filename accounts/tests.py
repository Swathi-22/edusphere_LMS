from django.test import TestCase
from django.test import override_settings
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib import admin
from django.test import RequestFactory
from courses.models import Category, Course, CourseSection, Lesson
from .admin import CustomUserAdmin
from .email_service import RegistrationEmailError


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class RegistrationEmailTests(TestCase):
    def setUp(self):
        from django.core import mail
        mail.outbox.clear()

    def register(self, role, username):
        return self.client.post(reverse('register'), {
            'username': username,
            'email': f'{username}@example.com',
            'password': 'Strong-test-password-2026',
            'confirm_password': 'Strong-test-password-2026',
            'role': role,
        })

    def test_student_registration_sends_confirmation_email(self):
        response = self.register('STUDENT', 'new-student')

        from django.core import mail
        self.assertRedirects(response, reverse('login'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['new-student@example.com'])
        self.assertIn('student account is ready', mail.outbox[0].body)

    def test_instructor_registration_sends_approval_status_email(self):
        response = self.register('INSTRUCTOR', 'new-instructor')

        from django.core import mail
        self.assertRedirects(response, reverse('login'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['new-instructor@example.com'])
        self.assertIn('awaiting administrator approval', mail.outbox[0].body)

    def test_failed_email_is_reported_but_account_registration_succeeds(self):
        from unittest.mock import patch

        with patch(
            'accounts.views.send_registration_email',
            side_effect=RegistrationEmailError('Email service unavailable.'),
        ):
            response = self.client.post(reverse('register'), {
                'username': 'email-failure',
                'email': 'email-failure@example.com',
                'password': 'Strong-test-password-2026',
                'confirm_password': 'Strong-test-password-2026',
                'role': 'STUDENT',
            }, follow=True)

        self.assertEqual(response.redirect_chain, [(reverse('login'), 302)])
        self.assertTrue(
            get_user_model().objects.filter(username='email-failure').exists()
        )
        self.assertContains(response, 'Email service unavailable.')

    def test_superuser_creation_sends_registration_email(self):
        user = get_user_model().objects.create_superuser(
            username='new-admin',
            email='new-admin@example.com',
            password='Strong-test-password-2026',
        )

        from django.core import mail
        self.assertEqual(user.role, get_user_model().Role.ADMIN)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['new-admin@example.com'])
        self.assertIn('administrator account is ready', mail.outbox[0].body)

    def test_admin_site_user_creation_sends_registration_email(self):
        user = get_user_model()(
            username='admin-created-student',
            email='admin-created-student@example.com',
            role=get_user_model().Role.STUDENT,
        )
        request = RequestFactory().post('/django-admin/accounts/user/add/')
        model_admin = CustomUserAdmin(get_user_model(), admin.site)

        model_admin.save_model(request, user, form=None, change=False)

        from django.core import mail
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['admin-created-student@example.com'])


class AdminCategorySearchTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='test-password',
            role=user_model.Role.ADMIN,
        )
        self.client.force_login(self.admin)
        Category.objects.create(name='Data Science', description='Machine learning and analytics')
        Category.objects.create(name='Design', description='Visual and user experience')

    def test_search_matches_category_name_and_description(self):
        response = self.client.get(reverse('admin_categories'), {'search': 'machine'})
        self.assertContains(response, 'Data Science')
        self.assertNotContains(response, '>Design<')

        response = self.client.get(reverse('admin_categories'), {'search': 'Design'})
        self.assertContains(response, '<strong>Design</strong>')
        self.assertNotContains(response, '<strong>Data Science</strong>')


class InstructorLessonEditTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.instructor = user_model.objects.create_user(
            username='instructor',
            email='instructor@example.com',
            password='test-password',
            role=user_model.Role.INSTRUCTOR,
        )
        category = Category.objects.create(name='Programming')
        course = Course.objects.create(
            title='Python Basics',
            instructor=self.instructor,
            category=category,
        )
        section = CourseSection.objects.create(course=course, title='Introduction')
        self.lesson = Lesson.objects.create(section=section, title='First lesson')
        self.client.force_login(self.instructor)

    def test_dashboard_shows_course_overview_and_recent_course(self):
        response = self.client.get(reverse('instructor_dashboard'))

        self.assertContains(response, 'Welcome back, instructor')
        self.assertContains(response, 'Total courses')
        self.assertContains(response, 'Python Basics')
        self.assertContains(response, 'Needs changes')

    def test_course_list_renders_course_card_and_actions(self):
        response = self.client.get(reverse('instructor_courses'))

        self.assertContains(response, 'Python Basics')
        self.assertContains(response, 'Manage content')
        self.assertContains(response, 'Edit details')
        self.assertContains(response, 'Submit for review')

    def test_course_content_displays_curriculum_and_lesson_edit_action(self):
        response = self.client.get(
            reverse('instructor_course_content', args=[self.lesson.section.course_id])
        )

        self.assertContains(response, 'Course workspace')
        self.assertContains(response, 'Introduction')
        self.assertContains(response, 'First lesson')
        self.assertContains(
            response,
            reverse('instructor_lesson_edit', args=[self.lesson.id]),
        )

    def test_instructor_can_update_lesson(self):
        response = self.client.post(
            reverse('instructor_lesson_edit', args=[self.lesson.id]),
            {'title': 'Updated lesson', 'description': 'Updated description',
             'video_url': 'https://example.com/video', 'transcript': 'Updated transcript',
             'duration_minutes': 12, 'order': 1},
        )

        self.assertRedirects(
            response,
            reverse('instructor_course_content', args=[self.lesson.section.course_id]),
        )
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, 'Updated lesson')
        self.assertEqual(self.lesson.description, 'Updated description')
        self.assertEqual(self.lesson.video_url, 'https://example.com/video')

    def test_instructor_cannot_edit_another_instructors_lesson(self):
        user_model = get_user_model()
        other_instructor = user_model.objects.create_user(
            username='other-instructor',
            email='other-instructor@example.com',
            password='test-password',
            role=user_model.Role.INSTRUCTOR,
        )
        self.client.force_login(other_instructor)

        response = self.client.get(reverse('instructor_lesson_edit', args=[self.lesson.id]))

        self.assertEqual(response.status_code, 404)
