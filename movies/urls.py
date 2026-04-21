from django.urls import path
from .views import *

urlpatterns = [
    path('all/', all_movies),
    path('<int:movie_id>/', movie),
    path('movie_like/add/<int:movie_id>/', add_like),
    path('movie_review/add/<int:movie_id>/', add_review),
    path('movie_reviews/<int:movie_id>/', movie_reviews, name='movie_reviews'),
    path('movie_comments/<int:movie_id>/', movie_comments, name='movie_comments'),
    path('user_reviews/<int:user_id>/', user_reviews, name='user_reviews'),
    path('actor/<int:actor_id>/', actor, name='actor'),
    path('', index)
]
