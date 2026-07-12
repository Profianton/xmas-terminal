import inspect
from typing import Protocol

from fastapi import Request
from fastapi.params import Depends as DependsType
from fastapi.dependencies.utils import analyze_param, get_dependant, solve_dependencies
from fastapi.dependencies.models import Dependant
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Scope, Receive, Send
from contextlib import AsyncExitStack
from typing import Iterable


class AnnotatedType(Protocol):
    """this forces mypy to check if Any is handled correctly"""


def depends_from_annotated(
    dep: AnnotatedType,
) -> DependsType:
    d = analyze_param(
        param_name="APIRouter Dependency",
        annotation=dep,
        value=inspect.Signature.empty,
        is_path_param=False,
    ).depends

    assert d is not None, (
        "APIRouter dependency must be a Depends or be Annotated with Depends"
    )
    return d


class DependencyWrapper:
    def __init__(
        self,
        app: ASGIApp,
        dependencies: Iterable[DependsType],
    ):
        self.app = app

        #
        # Create a fake endpoint solely to host the dependencies.
        #
        async def __dependency_endpoint():
            pass

        __dependency_endpoint.__signature__ = inspect.Signature(  # type: ignore
            parameters=[
                inspect.Parameter(
                    f"dep_{i}",
                    inspect.Parameter.POSITIONAL_OR_KEYWORD,
                    default=dep,
                )
                for i, dep in enumerate(dependencies)
            ]
        )

        self.dependant: Dependant = get_dependant(
            path="/",
            call=__dependency_endpoint,
        )

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive)
        async with AsyncExitStack() as inner_astack:
            async with AsyncExitStack() as function_astack:
                request.scope["fastapi_inner_astack"] = inner_astack
                request.scope["fastapi_function_astack"] = function_astack

                solved = await solve_dependencies(
                    request=request,
                    dependant=self.dependant,
                    body=None,
                    async_exit_stack=function_astack,
                    embed_body_fields=False,
                )

                if solved.errors:
                    exc = RequestValidationError(solved.errors)
                    response = JSONResponse(
                        {"detail": exc.errors()},
                        status_code=422,
                    )
                    await response(scope, receive, send)
                    return

                await self.app(scope, receive, send)
