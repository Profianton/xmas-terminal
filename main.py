import pathlib

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import live_reloading
from add_http_status_codes import add_http_status_codes
from env import env
from utils import DependencyWrapper, Jinja2Templates, url_for
from utils.logging import dont_log

if env.sentry.backend_config is not None:
    import sentry_sdk

    sentry_sdk.init(
        **env.sentry.backend_config,
    )

app = FastAPI(**env.fastapi_options)

templates = Jinja2Templates(pathlib.Path(__file__).parent / "templates")

add_http_status_codes(app)


app.include_router(live_reloading.router, prefix="/live_reloading")


staticfilesdir = pathlib.Path(__file__).parent / "static"
staticfilesdir.mkdir(parents=True, exist_ok=True)
app.mount(
    "/static",
    DependencyWrapper(StaticFiles(directory=staticfilesdir), [dont_log]),
)


def consts():
    d = {
        "GLOBAL_STATIC_FILES_PREFIX": "/static",
        "is_prod": env.is_prod,
        "SENTRY_FRONTEND_URL": env.sentry.frontend_url,
        "LIVE_RELOADING_JS": url_for(live_reloading.js),
    }
    return d


@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(request, "index.html", {**consts()})


favicon_path = staticfilesdir / "favicon.ico"
if favicon_path.exists():

    @app.get("/favicon.ico")
    def favicon():
        return FileResponse(favicon_path)
