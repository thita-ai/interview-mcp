from django.conf import settings

from .text import words


def banned_words():
    return {word.casefold() for word in settings.BANNED_WORDS}


def is_clean(value):
    return banned_words().isdisjoint(words(value))
