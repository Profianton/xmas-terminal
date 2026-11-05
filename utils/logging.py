import logging

from fastapi import Depends
from fastapi.requests import HTTPConnection


@Depends
def dont_log(request: HTTPConnection):
    client = request.scope.get("client") or ("unknown", -1)
    request.scope["client"] = (f"|nolog| {client[0]}", client[1])


def register_Filters():
    class HttpFilter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            if isinstance(record.args, tuple):
                try:
                    if str(record.args[0]).startswith("|nolog| "):
                        return False
                except IndexError, TypeError:
                    return True
            return True

    logging.getLogger("uvicorn.access").addFilter(HttpFilter())

    logging.getLogger("uvicorn.error").addFilter(HttpFilter())


register_Filters()
