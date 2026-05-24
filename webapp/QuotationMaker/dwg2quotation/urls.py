from django.urls import path
from . import views

app_name = 'dwg2quotation'

urlpatterns = [
    path('', views.home, name='home'),
    path('catalogo/', views.catalogo, name='catalogo'),
    path('new-project/', views.new_project, name='new_project'),
    path('product/<int:id>/', views.product_detail, name='product_detail'),
    path('project/<int:project_id>/', views.project_detail, name='project_detail'),
    path('project/<int:project_id>/delete/', views.delete_project, name='delete_project'),
    path('get-similar-product/', views.get_similar_product_from_catalogue, name='get_similar_product'),
]
