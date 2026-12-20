from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.utils import timezone
from courses.models import Course, Category
from courses.forms import CategoryForm


User = get_user_model()

def admin_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_admin_user:
            messages.error(request, "You are not authorized to access this page.")
            return redirect('login')

        if not request.user.is_active:
            messages.error(request, "Your account is inactive.")
            return redirect('login')

        return view_func(request, *args, **kwargs)
    return wrapper


@admin_required
def dashboard(request):
    context = {'total_users': User.objects.count(),
               'total_students': User.objects.filter(role=User.Role.STUDENT).count(),
               'total_instructors': User.objects.filter(role=User.Role.INSTRUCTOR).count(),
               'pending_instructors': User.objects.filter(role=User.Role.INSTRUCTOR,is_approved=False).count(),
               'total_courses': Course.objects.count(),
               'published_courses': Course.objects.filter(status=Course.Status.PUBLISHED).count(),
               'pending_courses': Course.objects.filter(status=Course.Status.PENDING).count(),
               'total_categories': Category.objects.count(),
               'recent_users': User.objects.order_by('-date_joined')[:5],
               'recent_courses': Course.objects.select_related('instructor', 'category').order_by('-created_at')[:5],}
    return render(request, 'admin/dashboard.html', context)


@admin_required
def user_list(request):
    users = User.objects.all().order_by('-date_joined')
    search = request.GET.get('search', '').strip()
    role = request.GET.get('role', '')
    status = request.GET.get('status', '')
    if search:
        users = users.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search)
        )

    if role in User.Role.values:
        users = users.filter(role=role)
    if status == 'active':
        users = users.filter(is_active=True)
    elif status == 'inactive':
        users = users.filter(is_active=False)
    paginator = Paginator(users, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request,'admin/users.html',{'page_obj': page_obj,'search': search,'selected_role': role,'selected_status': status,})


@admin_required
@require_POST
def toggle_user_status(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    if user.pk == request.user.pk:
        messages.error(request, "You cannot deactivate your own account.")
        return redirect('admin_users')

    if user.is_superuser:
        messages.error(request, "A superuser account cannot be deactivated here.")
        return redirect('admin_users')

    user.is_active = not user.is_active
    user.save(update_fields=['is_active'])

    if user.is_active:
        messages.success(request, "User account activated.")
    else:
        messages.success(request, "User account deactivated.")
    return redirect('admin_users')


@admin_required
def instructor_list(request):
    instructors = User.objects.filter(role=User.Role.INSTRUCTOR).order_by('-date_joined')
    search = request.GET.get('search', '').strip()
    status = request.GET.get('status', '')
    if search:
        instructors = instructors.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search)
        )

    if status == 'pending':
        instructors = instructors.filter(is_approved=False)
    elif status == 'approved':
        instructors = instructors.filter(is_approved=True)
    paginator = Paginator(instructors, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request,'admin/instructors.html',{'page_obj': page_obj,'search': search,'selected_status': status,})


@admin_required
@require_POST
def approve_instructor(request, user_id):
    instructor = get_object_or_404(User,pk=user_id,role=User.Role.INSTRUCTOR)
    instructor.is_approved = True
    instructor.save(update_fields=['is_approved'])
    messages.success(request,f"Instructor {instructor.username} approved successfully.")
    return redirect('admin_instructors')


@admin_required
@require_POST
def reject_instructor(request, user_id):
    instructor = get_object_or_404(User,pk=user_id,role=User.Role.INSTRUCTOR)
    if instructor.is_superuser:
        messages.error(request, "Cannot reject a superuser account.")
        return redirect('admin_instructors')

    instructor.is_approved = False
    instructor.is_active = False
    instructor.save(update_fields=['is_approved', 'is_active'])
    messages.success(request,f"Instructor {instructor.username} rejected.")
    return redirect('admin_instructors')


@admin_required
def course_list(request):
    courses = Course.objects.select_related('instructor','category').order_by('-created_at')
    search = request.GET.get('search', '').strip()
    status = request.GET.get('status', '')

    if search:
        courses = courses.filter(
            Q(title__icontains=search) |
            Q(instructor__username__icontains=search) |
            Q(instructor__first_name__icontains=search) |
            Q(instructor__last_name__icontains=search) |
            Q(instructor__email__icontains=search) |
            Q(category__name__icontains=search)
        )

    if status in Course.Status.values:
        courses = courses.filter(status=status)
    paginator = Paginator(courses, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request,'admin/courses.html',{'page_obj': page_obj,'search': search,'selected_status': status,'statuses': Course.Status.choices,})


@admin_required
def course_review(request, course_id):
    course = get_object_or_404(Course.objects.select_related('instructor', 'category'),pk=course_id)
    return render(request,'admin/course_review.html',{'course': course})


@admin_required
@require_POST
def approve_course(request, course_id):
    course = get_object_or_404(Course,pk=course_id)
    if course.status != Course.Status.PENDING:
        messages.error(request, "Only pending courses can be approved.")
        return redirect('admin_courses')

    if (course.instructor.role != User.Role.INSTRUCTOR or not course.instructor.is_approved or not course.instructor.is_active):
        messages.error(request,"The course instructor is not an active, approved instructor.")
        return redirect('admin_courses')

    course.status = Course.Status.PUBLISHED
    course.published_at = timezone.now()
    course.rejection_reason = ''
    course.save(update_fields=['status','published_at','rejection_reason','updated_at'])
    messages.success(request, "Course published successfully.")
    return redirect('admin_courses')


@admin_required
@require_POST
def reject_course(request, course_id):
    course = get_object_or_404(Course,pk=course_id)
    if course.status != Course.Status.PENDING:
        messages.error(request, "Only pending courses can be rejected.")
        return redirect('admin_courses')

    reason = request.POST.get('reason', '').strip()

    if not reason:
        messages.error(request, "Please provide a rejection reason.")
        return redirect('admin_course_review', course_id=course.id)

    course.status = Course.Status.REJECTED
    course.rejection_reason = reason
    course.save(update_fields=['status','rejection_reason','updated_at'])
    messages.success(request, "Course rejected.")
    return redirect('admin_courses')


@admin_required
def category_list(request):
    categories = Category.objects.annotate(course_count=Count('courses')).order_by('name')
    search = request.GET.get('search', '').strip()
    if search:
        categories = categories.filter(
            Q(name__icontains=search) |
            Q(description__icontains=search)
        )
    return render(request,'admin/categories.html',{'categories': categories,'form': CategoryForm(),'search': search,})


@admin_required
@require_POST
def category_create(request):
    form = CategoryForm(request.POST)
    if form.is_valid():
        form.save()
        messages.success(request, "Category created successfully.")
    else:
        messages.error(request, "Please correct the category details.")
    return redirect('admin_categories')


@admin_required
@require_POST
def category_update(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    form = CategoryForm(request.POST, instance=category)
    if form.is_valid():
        form.save()
        messages.success(request, "Category updated successfully.")
    else:
        messages.error(request, "Unable to update category.")
    return redirect('admin_categories')


@admin_required
@require_POST
def category_delete(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    try:
        category.delete()
        messages.success(request, "Category deleted successfully.")
    except Exception:
        messages.error(request,"This category cannot be deleted because it is being used by courses.")
    return redirect('admin_categories')