"""
A set of helpers for creating urls by endpoint.

source:https://gist.github.com/jacksmith15/b220686eae16d52a10ef59b5de09c213
(modified by ProfiAnton)
"""

from typing import Any, Callable, Concatenate, Generator, ParamSpec, cast
from fastapi.routing import APIRoute, APIWebSocketRoute, iter_route_contexts
from fastapi import FastAPI
from fastapi.dependencies.utils import request_params_to_args
from fastapi.staticfiles import StaticFiles
from starlette.routing import Mount, Route
from furl import furl
from pydantic import create_model, ValidationError
from pydantic_core import to_jsonable_python

from functools import cache


def get_routes(
    app: FastAPI, prefix=""
) -> Generator[
    tuple[str, Route | APIWebSocketRoute | StaticFiles],
    None,
    None,
]:
    for route_context in iter_route_contexts(app.routes):
        route = route_context.original_route
        route_prefix = prefix
        effective_path = route_context.path
        if effective_path in (None, ""):
            starlette_route = getattr(route_context._route_context, "starlette_route", None)
            effective_path = getattr(starlette_route, "path", effective_path)
        original_path = getattr(route, "path", None)
        if (
            isinstance(effective_path, str)
            and isinstance(original_path, str)
            and effective_path.endswith(original_path)
        ):
            route_prefix += effective_path[: -len(original_path)]

        if isinstance(route, APIWebSocketRoute):
            yield (route_prefix, route)
        elif isinstance(route, Route):
            yield (route_prefix, route)
        elif isinstance(route, Mount):
            if isinstance(route.app, FastAPI):
                yield from get_routes(route.app, route_prefix + route.path)
            elif isinstance(route.app, StaticFiles):
                yield (route_prefix + route.path, route.app)
            else:
                pass  # unhandled and unneeded
        else:
            print(route)


@cache
def get_route_by_function(
    app: FastAPI, endpoint: Callable
) -> tuple[str, APIRoute | APIWebSocketRoute]:
    for prefix, route in get_routes(app):
        if not isinstance(route, APIRoute | APIWebSocketRoute):
            continue
        # if "GET" not in route.methods:
        # continue

        if route.endpoint == endpoint:
            return prefix, route
    raise KeyError(
        f"No GET route registered with endpoint:{endpoint.__name__}, {endpoint}"
    )


@cache
def get_route_by_name(
    app: FastAPI, name: str
) -> tuple[str, APIRoute | APIWebSocketRoute]:
    """Get a route by name from a ``FastAPI`` application."""
    for prefix, route in get_routes(app):
        if not isinstance(route, APIRoute | APIWebSocketRoute):
            continue
        # if "GET" not in route.methods:
        #     continue
        if route.name == name:
            return prefix, route
    raise KeyError(f"No GET route registered with name: {name}")


def get_route(
    app: FastAPI, endpoint: Callable | str
) -> tuple[str, APIRoute | APIWebSocketRoute | StaticFiles]:
    if isinstance(endpoint, str):
        return get_route_by_name(app, endpoint)
    elif isinstance(endpoint, StaticFiles):
        for prefix, route in get_routes(app):
            if route == endpoint:
                return prefix, endpoint
        raise KeyError(f"StaticFiles route not registered: {endpoint}")
    else:
        return get_route_by_function(app, endpoint)


URLErrorModel = create_model("URLErrorModel")
"""Dummy model with which to bind validation errors on URL resolution."""


class URLFactory:
    """Factory for generating valid URLs from ``fastapi.APIRoute | fastapi.APIWebSocketRoute``.
    Leverages the same parameter validation and error reporting used at
    runtime. Only supports path and query parameters, as other parameters
    are not expressed in the URL.
    """

    def __init__(self, route: APIRoute | APIWebSocketRoute, prefix=""):
        self.prefix = prefix
        self.dependant = route.dependant
        self.path_param_names = {param.alias for param in self.dependant.path_params}
        self.query_param_names = {param.alias for param in self.dependant.query_params}

    def get_path(self, **kwargs) -> str:
        """Resolve a path for the ``APIRoute``, validating path and query parameters.
        :param kwargs: Path and query parameters to apply to the url.
        """
        path_params: dict[str, Any] = to_jsonable_python(
            {
                key: value
                for key, value in kwargs.items()
                if key in self.path_param_names
            }
        )
        query_params: dict[str, Any] = to_jsonable_python(
            {
                key: value
                for key, value in kwargs.items()
                if key in self.query_param_names
            }
        )
        _, path_errors = request_params_to_args(self.dependant.path_params, path_params)
        _, query_errors = request_params_to_args(
            self.dependant.query_params, query_params
        )
        errors = path_errors + query_errors
        if errors != []:
            raise ValidationError(errors, URLErrorModel)

        path = furl(cast(str, self.dependant.path).format(**path_params))
        for key, value in query_params.items():
            path.args[key] = str(value)
        path_str = str(path)
        path_str = self.prefix + path_str
        return path_str


@cache
def create_url_factory(app: FastAPI, endpoint: Callable | str):
    prefix, route = get_route(app, endpoint)
    if isinstance(route, StaticFiles):

        class factory:
            @staticmethod
            def get_path():
                return prefix

        return factory
    return URLFactory(route, prefix)


P = ParamSpec("P")


def url_for(
    app: FastAPI,
    endpoint: Callable[Concatenate[int, P], Any],
    *args: P.args,
    **kwargs: P.kwargs,
):
    if args != ():
        raise ValueError
    return create_url_factory(app, endpoint).get_path(**kwargs)
