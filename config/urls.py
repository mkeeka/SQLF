from core.views import home, fpl, fpl_team
from django.contrib import admin
from django.urls import path
from django.views.generic import RedirectView

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='home', permanent=True, query_string=True)),
    path('fpl', home, name='home'),
    path('fpl/standings', fpl, name='fpl_standings'),
    path('admin/', admin.site.urls),
    path("fpl/teams/<int:entry_id>", fpl_team, name='fpl_team'),
]
