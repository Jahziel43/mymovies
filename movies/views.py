from django.shortcuts import render
from django.http import HttpResponse, HttpResponseRedirect
from django.contrib.auth.models import User
from django.db.models import Avg, Case, IntegerField, Value, When
from django.db.models import Q
from movies.models import Movie, MovieCredit, MovieReview, Person, MovieLike
from movies.forms import MovieReviewForm, MovieCommentForm

def all_movies(request):
    sort_by = request.GET.get('sort', 'date')
    direction = request.GET.get('direction', 'desc')
    search_value = request.GET.get('search', '').strip()

    if sort_by not in ['date', 'alphabet', 'popular']:
        sort_by = 'date'
    if direction not in ['asc', 'desc']:
        direction = 'desc'

    movies = Movie.objects.annotate(
        avg_rating=Avg('moviereview__rating'),
        has_rating=Case(
            When(moviereview__rating__isnull=False, then=Value(1)),
            default=Value(0),
            output_field=IntegerField(),
        ),
    ).distinct()

    if search_value:
        movies = movies.filter(
            Q(title__icontains=search_value) |
            Q(overview__icontains=search_value)
        )

    if sort_by == 'alphabet':
        ordering = 'title' if direction == 'asc' else '-title'
        movies = movies.order_by(ordering, '-release_date')
    elif sort_by == 'popular':
        if direction == 'asc':
            movies = movies.order_by('-has_rating', 'avg_rating', 'release_date', 'title')
        else:
            movies = movies.order_by('-has_rating', '-avg_rating', '-release_date', 'title')
    else:
        ordering = 'release_date' if direction == 'asc' else '-release_date'
        movies = movies.order_by(ordering, 'title')

    context = {
        'movies': movies,
        'message': 'welcome',
        'sort_by': sort_by,
        'direction': direction,
        'search_value': search_value,
    }
    return render(request, 'movies/allmovies.html', context=context)

# Create your views here.
def index(request):
    recent_movies = Movie.objects.order_by('-release_date')[:8]
    recommended_movies = Movie.objects.annotate(
        avg_rating=Avg('moviereview__rating')
    ).filter(
        avg_rating__isnull=False
    ).order_by('-avg_rating', '-release_date')[:6]
    context = {
        'movies': recent_movies,
        'recent_movies': recent_movies,
        'recommended_movies': recommended_movies,
        'message': 'welcome',
        'search_value': request.GET.get('search', '').strip(),
    }
    return render(request,'movies/index.html', context=context )
    
def movie(request, movie_id):
    movie = Movie.objects.get(id=movie_id)
    credits = MovieCredit.objects.filter(movie=movie).select_related('person', 'job')
    review_form = MovieReviewForm()
    context = { 'movie':movie, 'credits':credits, 'saludo':'welcome', 'review_form':review_form }
    return render(request,'movies/movie.html', context=context )

def actor(request, actor_id):
    actor = Person.objects.get(id=actor_id)
    movies = MovieCredit.objects.filter(person=actor).select_related('movie', 'job')
    context = { 'actor':actor, 'movies':movies }
    return render(request,'movies/actor.html', context=context )

def movie_reviews(request, movie_id):
    movie = Movie.objects.get(id=movie_id)
    return render(request,'movies/reviews.html', context={'movie':movie } )

def movie_comments(request, movie_id):
    movie = Movie.objects.get(id=movie_id)
    return render(request, 'movies/comments.html', context={'movie': movie})

def user_reviews(request, user_id):
    review_user = User.objects.get(id=user_id)
    reviews = MovieReview.objects.filter(user=review_user).select_related('movie').order_by('-id')
    context = {'review_user': review_user, 'reviews': reviews}
    return render(request, 'movies/user_reviews.html', context=context)
    
def add_like(request,movie_id):
    form = None
    movie = Movie.objects.get(id=movie_id)
    if request.method == 'POST':
        form = MovieCommentForm(request.POST)
        if form.is_valid():
            review = form.cleaned_data['review']
            movie_like = MovieLike(
                    movie=movie,
                    review=review,
                    user=request.user)
            movie_like.save()
            return HttpResponse(status=204,
                                headers={'HX-Trigger': 'listChanged'})
    else:
        form = MovieCommentForm()
        return render(request,
                  'movies/movie_comment_form.html',
                  {'form': form, 'movie':movie})

def add_review(request, movie_id):
    form = None
    movie = Movie.objects.get(id=movie_id)
    if request.method == 'POST':
        form = MovieReviewForm(request.POST)
        if form.is_valid():
            rating = form.cleaned_data['rating']
            title  = form.cleaned_data['title']
            review = form.cleaned_data['review']
            movie_review = MovieReview(
                    movie=movie,
                    rating=rating,
                    title=title,
                    review=review,
                    user=request.user)
            movie_review.save()
            return HttpResponse(status=204,
                                headers={'HX-Trigger': 'listChanged'})
    else:
        form = MovieReviewForm()
        return render(request,
                  'movies/movie_review_form.html',
                  {'movie_review_form': form, 'movie':movie})
