from .controllers import account, actors, charts, moderation, movies, notifications, reviews, watchlist

urlpatterns = [
    *charts.routes,
    *movies.routes,
    *reviews.routes,
    *actors.routes,
    *watchlist.routes,
    *notifications.routes,
    *account.routes,
    *moderation.routes,
]
