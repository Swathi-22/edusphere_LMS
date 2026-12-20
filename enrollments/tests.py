from django.test import TestCase
from django.test import override_settings
from django.urls import reverse
from django.contrib.auth import get_user_model
from courses.models import Category, Course, CourseSection, Lesson
from .models import WishlistItem, CartItem, Enrollment, LessonProgress, Order
User=get_user_model()

class CommerceConstraintTests(TestCase):
 def setUp(self):
  self.student=User.objects.create_user(username='student1',email='s@example.com',password='Pass12345',role='STUDENT')
  self.instructor=User.objects.create_user(username='teacher1',email='t@example.com',password='Pass12345',role='INSTRUCTOR',is_approved=True)
  self.category=Category.objects.create(name='Python')
  self.course=Course.objects.create(title='Django',description='Learn Django',category=self.category,instructor=self.instructor,status='PUBLISHED',price='100.00')
 def test_catalogue_has_a_named_courses_url_and_root_remains_available(self):
  catalogue_url=reverse('course_catalogue')

  self.assertEqual(catalogue_url,'/courses/')
  self.assertEqual(self.client.get(catalogue_url).status_code,200)
  self.assertEqual(self.client.get('/').status_code,200)
 def test_catalogue_excludes_unpublished_courses(self):
  Course.objects.create(title='Draft Course',description='Not public yet',category=self.category,instructor=self.instructor,status='DRAFT')

  response=self.client.get(reverse('course_catalogue'))

  self.assertContains(response,'Django')
  self.assertNotContains(response,'Draft Course')
 def test_wishlist_shows_course_details_and_actions(self):
  self.client.force_login(self.student)
  WishlistItem.objects.create(student=self.student,course=self.course)

  response=self.client.get(reverse('student_wishlist'))

  self.assertContains(response,'Django')
  self.assertContains(response,'teacher1')
  self.assertContains(response,'View course')
  self.assertContains(response,'Add to cart')
  self.assertContains(response,'Remove Django from wishlist')
 def test_student_dashboard_renders_learning_cards_and_tutor_link(self):
  self.client.force_login(self.student)
  enrollment=Enrollment.objects.create(student=self.student,course=self.course)
  section=CourseSection.objects.create(course=self.course,title='Foundations')
  completed_lesson=Lesson.objects.create(section=section,title='First topic')
  Lesson.objects.create(section=section,title='Second topic')
  LessonProgress.objects.create(enrollment=enrollment,lesson=completed_lesson,completed=True)

  response=self.client.get(reverse('student_dashboard'))

  self.assertContains(response,'Welcome back, student1')
  self.assertContains(response,'Django')
  self.assertContains(response,'Ask the AI tutor')
  self.assertContains(response,'50%')
  self.assertContains(response,'1 of 2 lessons completed')
 def test_student_dashboard_shows_course_discovery_empty_state(self):
  self.client.force_login(self.student)

  response=self.client.get(reverse('student_dashboard'))

  self.assertContains(response,'Your learning journey starts here')
  self.assertContains(response,'Find a course that sparks your curiosity.')
  self.assertContains(response,'Explore courses')
  self.assertContains(response,reverse('course_catalogue'))
 def test_payment_setup_page_shows_when_either_razorpay_key_is_missing(self):
  self.client.force_login(self.student)
  order=Order.objects.create(student=self.student,order_number='EDU-TEST-ORDER',total='100.00')

  for key_id,key_secret in [('', 'test-secret'), ('test-key', '')]:
   with self.subTest(key_id=bool(key_id),key_secret=bool(key_secret)):
    with override_settings(RAZORPAY_KEY_ID=key_id,RAZORPAY_KEY_SECRET=key_secret):
     response=self.client.get(reverse('payment_start',args=[order.id]))

    self.assertContains(response,'Razorpay setup required')
    self.assertContains(response,'RAZORPAY_KEY_ID=')
    self.assertContains(response,'RAZORPAY_KEY_SECRET=')
 def test_payment_verification_is_blocked_without_razorpay_secret(self):
  self.client.force_login(self.student)
  order=Order.objects.create(student=self.student,order_number='EDU-NO-SECRET',total='100.00')

  with override_settings(RAZORPAY_KEY_SECRET=''):
   response=self.client.post(reverse('payment_verify'),{'order_id':order.id})

  self.assertRedirects(response,reverse('payment_start',args=[order.id]))
  order.refresh_from_db()
  self.assertEqual(order.status,Order.Status.PENDING)
 def test_published_course_detail_shows_lesson_description_and_duration(self):
  section=CourseSection.objects.create(course=self.course,title='Getting started',description='Start here')
  Lesson.objects.create(section=section,title='Install Django',description='Set up your environment.',duration_minutes=25)

  response=self.client.get(reverse('course_detail',args=[self.course.slug]))

  self.assertContains(response,'Getting started')
  self.assertContains(response,'Set up your environment.')
  self.assertContains(response,'25 min')
  self.assertContains(response,'1 section')
  self.assertContains(response,'1 lesson')
  self.assertContains(response,'<details class="curriculum-section" open>',html=False)
 def test_catalogue_logout_submits_post_request(self):
  self.client.force_login(self.student)

  response=self.client.get(reverse('course_catalogue'))

  self.assertContains(response,f'<form method="post" action="{reverse("logout")}">',html=False)
  self.assertNotContains(response,f'<a class="btn btn-primary" href="{reverse("logout")}">Logout</a>',html=False)
 def test_wishlist_duplicate_get_or_create(self):
  WishlistItem.objects.get_or_create(student=self.student,course=self.course)
  WishlistItem.objects.get_or_create(student=self.student,course=self.course)
  self.assertEqual(WishlistItem.objects.filter(student=self.student).count(),1)
 def test_cart_duplicate_get_or_create(self):
  CartItem.objects.get_or_create(student=self.student,course=self.course)
  CartItem.objects.get_or_create(student=self.student,course=self.course)
  self.assertEqual(CartItem.objects.filter(student=self.student).count(),1)
 def test_enrollment_duplicate_get_or_create(self):
  Enrollment.objects.get_or_create(student=self.student,course=self.course)
  Enrollment.objects.get_or_create(student=self.student,course=self.course)
  self.assertEqual(Enrollment.objects.filter(student=self.student).count(),1)
