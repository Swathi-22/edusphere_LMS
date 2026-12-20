from django.contrib import admin
from .models import WishlistItem, CartItem, Order, OrderItem, Payment, Enrollment, LessonProgress
admin.site.register([WishlistItem, CartItem, Order, OrderItem, Payment, Enrollment, LessonProgress])
