import inspect
from typing import Protocol

from fastapi import params
from fastapi.dependencies.utils import analyze_param


class AnnotatedType(Protocol):
    """this forces mypy to check if Any is handled correctly"""


def depends_from_annotated(
    dep: AnnotatedType,
) -> params.Depends:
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
