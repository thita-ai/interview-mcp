# Movie reviews API

A small service for browsing movies, reviewing them, reporting bad reviews, keeping a watchlist and hearing about new
releases. This file is the contract: where the code and this file disagree, this file is right.

It runs as **one process that handles one request at a time**. You don't need locks or anything else for concurrent requests.

## Run the tests

    .venv/bin/python manage.py test

## Layout

`api/routes.py` collects the routes from `api/controllers/`. Rules shared by several endpoints are in `api/services/`.
`api/middleware.py` and `api/permissions.py` decide who may call what, and `api/serializers.py` reads and writes bodies.

## Signing in

Send `Authorization: Bearer <token>`. Errors look like `{"error": "message"}`.

| Situation | Status | Message |
|---|---|---|
| The endpoint needs an account and there is no valid token | 401 | Sign in first |
| The endpoint is for admins and the account isn't one | 403 | Admins only |

This is checked before anything else about the request. A method that isn't listed below for a path gets 405.

Other errors: a missing or badly formed value is 400, something that doesn't exist is 404, and something already done is 409.
A request that gets an error changes nothing.

## Lists

Lists take `?page=`, a whole number from 1 (otherwise 400). A page holds 10 items, and a page past the end is empty.
They return `page` and `total`, the number of items on all pages. The two charts below have no pages.

## Movies

A movie is `{"slug", "title", "year", "actors": [actor slugs]}`. Until it is published, only admins can change or publish it,
and everywhere else it doesn't exist.
A slug is lower case letters, digits and single hyphens, at most 50 characters. `title` is at most 200, an actor's `name`
at most 120, and `year` is a whole number from 1888 to 2100.

| Request | Who | Result |
|---|---|---|
| `GET /api/movies` | everyone | `movies`: published movies, by title. `?q=` keeps titles containing it, in any case, `?actor=` keeps that actor's movies |
| `GET /api/movies/top` | everyone | `movies`: up to 10 published movies with two or more reviews, best `average` (two decimals) first. Each has `slug`, `title`, `average`, `reviews` |
| `GET /api/movies/recent` | everyone | `movies`: up to 10 published movies, most recently published first |
| `GET /api/movies/<slug>` | everyone | The movie, plus `average` (null with no reviews), `reviews` (a count) and `on_watchlist` |
| `POST /api/movies` | admins | Adds a draft from `slug`, `title`, `year`, `actors`. 201. `top` and `recent` can't be slugs |
| `PATCH /api/movies/<slug>` | admins | Changes `title`, `year` or `actors` |
| `POST /api/movies/<slug>/publish` | admins | Publishes it. 409 if it already is |

Publishing tells everyone who follows an actor in the movie: `<title> (<year>) is out now`. Each person is told once,
however many of its actors they follow. The response is the movie plus `notified`, the number of people told.

## Reviews

A review is `{"id", "movie", "author", "rating", "text", "edited"}`.

| Request | Who | Result |
|---|---|---|
| `GET /api/movies/<slug>/reviews` | everyone | `reviews`: newest first, or `?sort=highest` or `lowest` |
| `POST /api/movies/<slug>/reviews` | signed in | 201. One review per person per movie, otherwise 409 |
| `PATCH /api/reviews/<id>` | the author, else 403 | Changes `rating`, `text` or both. Sending neither is 400 |
| `DELETE /api/reviews/<id>` | the author, else 403 | Removes it |

- `rating` is a whole number from 1 to 5. `text` can't be blank and is at most 2000 characters. Otherwise 400.
- A review containing a banned word gets 422 `Review contains a banned word`, when posted or edited.
  A **word** is an unbroken run of letters and digits. Everything else (spaces, punctuation, symbols, hyphens, underscores)
  only separates words. A banned word must match a whole word, in any case. So a longer word that merely contains one is fine.
- Each account has 5 review actions in any 60 seconds. Posting and editing share them; deleting uses none.
  After that, 429 `Too many reviews, try again in a minute`. Requests that are refused, for any reason, don't use one.
- A movie's `average` and `reviews` count never include hidden reviews.

## Reporting and moderation

| Request | Who | Result |
|---|---|---|
| `POST /api/reviews/<id>/flag` with `{"reason"}` | signed in | 201. `reason` is 1 to 200 characters. Not your own review (403), once per review (409) |
| `GET /api/moderation/flags` | admins | `reviews` with flags, most flagged first. Each is a review plus `flags` (a count) and `reasons` |
| `POST /api/moderation/reviews/<id>/hide` | admins | Hides the review. 409 if it already is |
| `POST /api/moderation/reviews/<id>/restore` | admins | Shows it again and clears its flags. 409 if it isn't hidden |
| `POST /api/moderation/reviews/<id>/dismiss` | admins | Clears its flags. 409 if it has none |

- Each account can send 10 flags in any 60 seconds, then 429. This is counted apart from review actions, and refused flags
  don't use one.
- A hidden review is left out of the movie's reviews and the queue, and can't be flagged (404). Its author still sees it
  under `me/reviews`.
- Hiding tells the author `Your review of <title> was hidden`, and everyone who flagged it
  `A review you flagged on <title> was removed`.

## Actors

| Request | Who | Result |
|---|---|---|
| `GET /api/actors` | everyone | `actors`: by name, each with `slug`, `name`, `followers` (a count) and `following` |
| `POST /api/actors` with `{"slug", "name"}` | admins | 201 |
| `GET /api/actors/<slug>` | everyone | The actor, plus `movies`: their published movies, newest year first |
| `POST` or `DELETE /api/actors/<slug>/follow` | signed in | Follow or unfollow. Repeating it is fine |

## Watchlist

| Request | Who | Result |
|---|---|---|
| `GET /api/watchlist` | signed in | `movies`: yours, in the order you added them |
| `POST /api/watchlist` with `{"movie": "<slug>"}` | signed in | 201, or 200 if it was already there |
| `DELETE /api/watchlist/<slug>` | signed in | Removes it. 404 if it isn't there |

## Notifications and your account

A notification is `{"id", "text", "read"}`.

| Request | Who | Result |
|---|---|---|
| `GET /api/notifications` | signed in | `notifications`: newest first, and `unread` for the badge |
| `POST /api/notifications/read` | signed in | Marks all as read |
| `POST /api/notifications/<id>/read` | signed in | Marks one of yours as read |
| `GET /api/me` | signed in | `username`, `unread`, `watchlist` (a count), `reviews` (how many you've written, hidden ones too), `following` (actor slugs, in order) |
| `GET /api/me/reviews` | signed in | `reviews`: yours, newest first, each with `hidden` |

`unread` is the number of all your unread notifications, whichever page you are on, and it is right as soon as anything
changes it.

## Settings

`REVIEW_LIMIT`, `REVIEW_WINDOW_SECONDS`, `FLAG_LIMIT`, `FLAG_WINDOW_SECONDS` and `BANNED_WORDS` come from
`config/settings.py`. Read them when a request arrives, not once at start-up, so they can be changed while the service runs.
