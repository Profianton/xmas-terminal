import hashlib
from collections.abc import Callable
from functools import lru_cache

from pydantic import computed_field

from . import fastapi_reverse
from .deps import DependencyWrapper, depends_from_annotated
from .jinja2 import Jinja2Templates


def computed_field_with_implicit_property(func: Callable):
    return computed_field(property(func))


@lru_cache
def sha256(text: str):
    return hashlib.sha256(text.encode()).hexdigest()


def url_for(endpoint: Callable, **kwargs):
    from main import app

    return fastapi_reverse.url_for(app, endpoint, **kwargs)


__all__ = [
    "Jinja2Templates",
    "computed_field_with_implicit_property",
    "depends_from_annotated",
    "sha256",
    "url_for",
    "depends_from_annotated",
    "Jinja2Templates",
    "DependencyWrapper",
]
