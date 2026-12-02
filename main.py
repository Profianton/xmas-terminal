from typing import Annotated

from annotated_types import Ge, Gt
from fastapi import Depends, FastAPI, Header, Query, Request, Response
from fastapi.responses import StreamingResponse

import tree
from env import env

if env.sentry.backend_config is not None:
    import sentry_sdk

    sentry_sdk.init(
        **env.sentry.backend_config,
    )

app = FastAPI()


def is_browser(
    user_agent: Annotated[str | None, Header()] = None,
    force_browser: bool | None = None,
) -> bool:
    if force_browser != None:
        return force_browser
    if not user_agent:
        return False
    if "curl" in user_agent.lower():
        return False
    return any(
        x in user_agent.lower() for x in ["mozilla", "chrome", "safari", "firefox"]
    )


@app.get("/")
def home(
    is_browser: Annotated[bool, Depends(is_browser)],
    request: Request,
    w: Annotated[int, Gt(0)] = 20,
    h: Annotated[int, Gt(0)] = 20,
    snowflake_chars: Annotated[str, Query(min_length=1)] = "*.",
    spf: Annotated[float, Ge(0.01)] = 0.05,
    use_unicode: bool = True,
):
    if is_browser:
        url = request.url.remove_query_params("force_browser")
        url_no_wh = url.remove_query_params(["w", "h"])
        separator = "&" if "?" in str(url_no_wh) else "?"
        url_bash_dynamic_wh = f'"{url_no_wh}{separator}w=$(tput cols)&h=$(tput lines)"'

        url_powershell_dynamic_wh = (
            f'"{url_no_wh.include_query_params(use_unicode="false")}&'
            "w=$($Host.UI.RawUI.WindowSize.Width)&"
            'h=$($Host.UI.RawUI.WindowSize.Height)"'
        )

        return Response(
            f"please use this website from the terminal by running:\n"
            f'curl -N "{url}"\n\n'
            f"for dynamic terminal size in bash:\n"
            f"curl -N {url_bash_dynamic_wh};reset\n\n"
            f"for dynamic terminal size in PowerShell:\n"
            f"try{{curl.exe -N {url_powershell_dynamic_wh}}}finally{{Clear-Host}}\n",
            media_type="text/plain",
        )
    return StreamingResponse(
        tree.main(lambda: (w, h), snowflake_chars, spf, use_unicode),
        media_type="application/octet-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
        },
    )
