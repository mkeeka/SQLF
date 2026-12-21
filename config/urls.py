from core.views import home, fpl
from django.contrib import admin
from django.urls import path

urlpatterns = [
    path('', home, name='home'),
    path('fpl/standings', fpl, name='fpl_standings'),
    path('admin/', admin.site.urls),
]
