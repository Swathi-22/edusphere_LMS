from django.contrib import admin
from .models import Category, Course


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name','slug','is_active','created_at',)
    search_fields = ('name',)
    list_filter = ('is_active',)

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title','instructor','category','level','status','created_at',)
    list_filter = ('status','level','category',)
    search_fields = ('title','instructor__username',)
    readonly_fields = ('created_at','updated_at','published_at',)
from .models import CourseSection, Lesson, LessonResource
admin.site.register([CourseSection, Lesson, LessonResource])
