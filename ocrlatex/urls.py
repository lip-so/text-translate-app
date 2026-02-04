from django.urls import path
from . import views

urlpatterns = [
    path('', views.upload_pdf_view, name='upload_pdf'),
    path('process_pdf/', views.process_pdf_task, name='process_pdf'),
    path('update_pdf/', views.update_pdf_view, name='update_pdf'),
    path('download_pdf/', views.download_pdf_view, name='download_pdf'),
]
