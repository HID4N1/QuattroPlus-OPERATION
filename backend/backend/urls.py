from django.contrib import admin
from django.urls import path
from django.urls import include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('users.urls')),  #users 
    path('api/quotas/', include('quotas.urls')),
    path('api/games/', include('games.urls')),
    path('api/cores/', include('cores.urls')),
    path('api/analytics/', include('analytics.urls'))
]
