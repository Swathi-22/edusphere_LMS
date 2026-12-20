from django.urls import path
from . import views as v
urlpatterns=[
 path('',v.course_catalogue,name='home'),
 path('courses/',v.course_catalogue,name='course_catalogue'),
 path('course/<slug:slug>/',v.course_detail,name='course_detail'),
 path('dashboard/',v.student_dashboard,name='student_dashboard'), 
 path('wishlist/',v.wishlist,name='student_wishlist'), 
 path('wishlist/<int:course_id>/toggle/',v.wishlist_toggle,name='wishlist_toggle'),
 path('cart/',v.cart,name='student_cart'), 
 path('cart/add/<int:course_id>/',v.cart_add,name='cart_add'),
 path('cart/remove/<int:item_id>/',v.cart_remove,name='cart_remove'), 
 path('checkout/',v.checkout,name='student_checkout'),
 path('payment/<int:order_id>/',v.payment_start,name='payment_start'), 
 path('payment/verify/',v.payment_verify,name='payment_verify'),
 path('my-learning/',v.my_learning,name='student_my_learning'), 
 path('learn/<int:course_id>/',v.learn_course,name='student_learn_course'), 
 path('lesson/<int:lesson_id>/complete/',v.lesson_complete,name='lesson_complete'),
]
