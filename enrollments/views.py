import uuid, json, hmac, hashlib
from decimal import Decimal
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.http import JsonResponse, HttpResponseBadRequest
from django.utils import timezone
from courses.models import Course, Lesson,Category
from accounts.decorators import student_required
from .models import WishlistItem, CartItem, Order, OrderItem, Payment, Enrollment, LessonProgress
from django.contrib.auth import get_user_model


@student_required
def student_dashboard(request):
    enrollments=list(
        Enrollment.objects.filter(student=request.user,is_active=True)
        .select_related('course','course__category')
        .annotate(
            total_lessons=Count('course__sections__lessons',distinct=True),
            completed_lessons=Count(
                'lesson_progress',
                filter=Q(lesson_progress__completed=True),
                distinct=True,
            ),
        )
        .order_by('-enrolled_at')
    )
    for enrollment in enrollments:
        enrollment.progress_percentage = (
            round(enrollment.completed_lessons * 100 / enrollment.total_lessons)
            if enrollment.total_lessons else 0
        )

    total_lessons=sum(enrollment.total_lessons for enrollment in enrollments)
    completed_lessons=sum(enrollment.completed_lessons for enrollment in enrollments)
    overall_progress=round(completed_lessons * 100 / total_lessons) if total_lessons else 0
    return render(request,'student/dashboard.html',{
        'enrollments':enrollments,
        'wishlist_count':WishlistItem.objects.filter(student=request.user).count(),
        'cart_count':CartItem.objects.filter(student=request.user).count(),
        'completed_lessons':completed_lessons,
        'total_lessons':total_lessons,
        'overall_progress':overall_progress,
    })


def course_catalogue(request):
    User = get_user_model()
    published_courses = (Course.objects.filter(status=Course.Status.PUBLISHED).select_related('category', 'instructor').order_by('-published_at'))
    courses = published_courses
    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    level = request.GET.get('level', '').strip()

    if q:
        courses = courses.filter(title__icontains=q)
    if category:
        courses = courses.filter(category__slug=category)
    if level:
        courses = courses.filter(level=level)

    instructor_ids = (published_courses.order_by().values_list('instructor_id', flat=True).distinct())
    instructors = (User.objects.filter(pk__in=instructor_ids).order_by('first_name', 'username')[:8])
    context = {'courses': courses,'categories': Category.objects.filter(is_active=True),'instructors': instructors,'q': q,'selected_category': category,'selected_level': level,}
    return render(request, 'student/catalogue.html', context)


def course_detail(request,slug):
    course=get_object_or_404(Course.objects.select_related('category','instructor'),slug=slug,status=Course.Status.PUBLISHED)
    sections=list(course.sections.prefetch_related('lessons').all())
    total_lessons=sum(len(section.lessons.all()) for section in sections)
    enrolled=request.user.is_authenticated and Enrollment.objects.filter(student=request.user,course=course,is_active=True).exists()
    wished=request.user.is_authenticated and WishlistItem.objects.filter(student=request.user,course=course).exists()
    return render(request,'student/course_detail.html',{'course':course,'sections':sections,'total_sections':len(sections),'total_lessons':total_lessons,'enrolled':enrolled,'wished':wished})


@student_required
@require_POST
def wishlist_toggle(request,course_id):
    course=get_object_or_404(Course,pk=course_id,status=Course.Status.PUBLISHED)
    item,created=WishlistItem.objects.get_or_create(student=request.user,course=course)
    if not created: item.delete(); messages.success(request,'Removed from wishlist.')
    else: messages.success(request,'Added to wishlist.')
    return redirect(request.POST.get('next') or 'student_wishlist')


@student_required
def wishlist(request):
    items=WishlistItem.objects.filter(student=request.user).select_related('course','course__instructor')
    return render(request,'student/wishlist.html',{'items':items})


@student_required
@require_POST
def cart_add(request,course_id):
    course=get_object_or_404(Course,pk=course_id,status=Course.Status.PUBLISHED)
    if Enrollment.objects.filter(student=request.user,course=course,is_active=True).exists():
        messages.info(request,'You already have access to this course.')
    else:
        CartItem.objects.get_or_create(student=request.user,course=course)
        messages.success(request,'Course added to cart.')
    return redirect(request.POST.get('next') or 'student_cart')


@student_required
def cart(request):
    items=CartItem.objects.filter(student=request.user).select_related('course')
    total=sum((x.course.price for x in items),Decimal('0.00'))
    return render(request,'student/cart.html',{'items':items,'total':total})


@student_required
@require_POST
def cart_remove(request,item_id):
    get_object_or_404(CartItem,pk=item_id,student=request.user).delete()
    messages.success(request,'Cart item removed.')
    return redirect('student_cart')


@student_required
@require_POST
def checkout(request):
    items=list(CartItem.objects.filter(student=request.user).select_related('course'))
    if not items: messages.error(request,'Your cart is empty.'); return redirect('student_cart')
    with transaction.atomic():
        total=sum((x.course.price for x in items),Decimal('0.00'))
        order=Order.objects.create(student=request.user,order_number='EDU-'+uuid.uuid4().hex[:12].upper(),subtotal=total,total=total)
        for item in items:
            if item.course.status!='PUBLISHED': continue
            OrderItem.objects.create(order=order,course=item.course,course_title=item.course.title,unit_price=item.course.price)
        if not order.items.exists(): order.delete(); messages.error(request,'No purchasable courses found.'); return redirect('student_cart')
        if order.total==0:
            order.status=Order.Status.PAID; order.paid_at=timezone.now(); order.save(update_fields=['status','paid_at'])
            for line in order.items.select_related('course'):
                Enrollment.objects.get_or_create(student=request.user,course=line.course,defaults={'order':order})
            CartItem.objects.filter(student=request.user,course__in=[x.course for x in items]).delete()
            messages.success(request,'Free course enrollment completed.')
            return redirect('student_dashboard')
        return redirect('payment_start',order_id=order.id)


@login_required(login_url='login')
def payment_start(request,order_id):
    order=get_object_or_404(Order,pk=order_id,student=request.user,status=Order.Status.PENDING)
    key_id=getattr(settings,'RAZORPAY_KEY_ID','rzp_test_UDZ7N9Km1twwaQ')
    key_secret=getattr(settings,'RAZORPAY_KEY_SECRET','fhfwzXUvZXzIFTAgjSNSEW3B')
    if not key_id or not key_secret:
        messages.error(request,'Razorpay is not configured yet. Add RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET to your environment.')
        return render(request,'student/payment_pending.html',{'order':order})
    try:
        import razorpay
        client=razorpay.Client(auth=(key_id,key_secret))
        rp_order=client.order.create({'amount':int(order.total*100),'currency':'INR','receipt':order.order_number,'notes':{'order_id':str(order.id)}})
        payment,_=Payment.objects.get_or_create(order=order,defaults={'amount':order.total})
        payment.provider_order_id=rp_order['id']; payment.save()
        return render(request,'student/payment.html',{'order':order,'payment':payment,'razorpay_key':key_id})
    except Exception as exc:
        messages.error(request,f'Unable to start payment: {exc}')
        return redirect('student_cart')


@login_required(login_url='login')
@require_POST
def payment_verify(request):
    order_id=request.POST.get('order_id'); rp_order=request.POST.get('razorpay_order_id',''); rp_payment=request.POST.get('razorpay_payment_id',''); signature=request.POST.get('razorpay_signature','')
    order=get_object_or_404(Order,pk=order_id,student=request.user,status=Order.Status.PENDING)
    if not settings.RAZORPAY_KEY_SECRET:
        messages.error(request,'Razorpay is not configured yet. Add both Razorpay keys before completing payment.')
        return redirect('payment_start',order_id=order.id)
    expected=hmac.new(settings.RAZORPAY_KEY_SECRET.encode(),f'{rp_order}|{rp_payment}'.encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected,signature):
        Payment.objects.filter(order=order).update(status='FAILED'); order.status=Order.Status.FAILED; order.save(update_fields=['status'])
        messages.error(request,'Payment signature verification failed. No course access was granted.')
        return redirect('student_cart')
    with transaction.atomic():
        payment=Payment.objects.select_for_update().get(order=order)
        payment.provider_payment_id=rp_payment; payment.signature=signature; payment.status='CAPTURED'; payment.save()
        order.status=Order.Status.PAID; order.paid_at=timezone.now(); order.save(update_fields=['status','paid_at'])
        for line in order.items.select_related('course'):
            Enrollment.objects.get_or_create(student=request.user,course=line.course,defaults={'order':order})
        CartItem.objects.filter(student=request.user,course__in=order.items.values('course_id')).delete()
    messages.success(request,'Payment verified. Your courses are now available.')
    return redirect('student_dashboard')


@student_required
def my_learning(request):
    enrollments=Enrollment.objects.filter(student=request.user,is_active=True).select_related('course')
    return render(request,'student/my_learning.html',{'enrollments':enrollments})


@student_required
def learn_course(request,course_id):
    enrollment=get_object_or_404(Enrollment,student=request.user,course_id=course_id,is_active=True)
    course=enrollment.course
    sections=course.sections.prefetch_related('lessons').all()
    return render(request,'student/learn_course.html',{'enrollment':enrollment,'course':course,'sections':sections})


@student_required
@require_POST
def lesson_complete(request,lesson_id):
    lesson=get_object_or_404(Lesson,pk=lesson_id,section__course__enrollments__student=request.user,section__course__enrollments__is_active=True)
    enrollment=get_object_or_404(Enrollment,student=request.user,course=lesson.section.course,is_active=True)
    LessonProgress.objects.update_or_create(enrollment=enrollment,lesson=lesson,defaults={'completed':True})
    messages.success(request,'Lesson marked as completed.')
    return redirect('student_learn_course',course_id=lesson.section.course_id)
