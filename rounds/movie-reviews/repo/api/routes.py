from .controllers import account, actors, charts, moderation, movies, notifications, reviews, watchlist

urlpatterns = [
    *movies.routes,
    *reviews.routes,
    *actors.routes,
    *watchlist.routes,
    *notifications.routes,
    *account.routes,
    *moderation.routes,
    *charts.routes,
]
