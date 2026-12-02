from typing import Annotated
from html import escape

from annotated_types import Ge, Gt, Le
from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.responses import HTMLResponse, StreamingResponse

import tree
from env import env

if env.sentry.backend_config is not None:
    import sentry_sdk

    sentry_sdk.init(**env.sentry.backend_config)

app = FastAPI()


BROWSER_TERMINAL_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Christmas Terminal</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/xterm@5.3.0/css/xterm.css" integrity="sha384-LJcOxlx9IMbNXDqJ2axpfEQKkAYbFjJfhXexLfiRJhjDU81mzgkiQq8rkV0j6dVh" crossorigin="anonymous">
  <style>
    :root { color-scheme: dark; background: #080b08; }
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 0; background: #080b08; }
    #terminal { width: 100%; height: 100vh; padding: 0; border: 0; border-radius: 0; background: #000; }
    .xterm { height: 100%; }
  </style>
</head>
<body>
  <main id="terminal" aria-label="Animated Christmas terminal"></main>
  <script src="https://cdn.jsdelivr.net/npm/xterm@5.3.0/lib/xterm.js" integrity="sha384-/nfmYPUzWMS6v2atn8hbljz7NE0EI1iGx34lJaNzyVjWGDzMv+ciUZUeJpKA3Glc" crossorigin="anonymous"></script>
  <script src="https://cdn.jsdelivr.net/npm/xterm-addon-fit@0.8.0/lib/xterm-addon-fit.js" integrity="sha384-AQLWHRKAgdTxkolJcLOELg4E9rE89CPE2xMy3tIRFn08NcGKPTsELdvKomqji+DL" crossorigin="anonymous"></script>
  <script>
    const terminal = new Terminal({ convertEol: false, cursorBlink: false, fontFamily: 'ui-monospace, SFMono-Regular, Consolas, monospace', fontSize: 15, theme: { background: '#000000', foreground: '#d8e8d8' }, scrollback: 0 });
    const fit = new FitAddon.FitAddon();
    terminal.loadAddon(fit);
    terminal.open(document.getElementById('terminal'));
    fit.fit();
    const params = new URLSearchParams(location.search);
    params.set('w', terminal.cols);
    params.set('h', terminal.rows);
    const controller = new AbortController();
    fetch('/?force_browser=false&' + params.toString(), { signal: controller.signal }).then(async response => {
      if (!response.ok || !response.body) throw new Error('Unable to start terminal stream');
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        terminal.write(decoder.decode(value, { stream: true }));
      }
    }).catch(error => { if (error.name !== 'AbortError') terminal.write('\\r\\nConnection error: ' + error.message); });
    window.addEventListener('beforeunload', () => controller.abort());
  </script>
</body>
</html>"""


def is_browser(
    user_agent: Annotated[str | None, Header()] = None,
    force_browser: bool | None = None,
) -> bool:
    if force_browser is not None:
        return force_browser
    if not user_agent:
        return False
    if "curl" in user_agent.lower():
        return False
    return any(x in user_agent.lower() for x in ["mozilla", "chrome", "safari", "firefox"])


@app.get("/")
def home(
    browser: Annotated[bool, Depends(is_browser)],
    request: Request,
    w: Annotated[int, Gt(0), Le(200)] = 20,
    h: Annotated[int, Gt(0), Le(200)] = 20,
    snowflake_chars: Annotated[str, Query(min_length=1)] = "*.",
    spf: Annotated[float, Ge(0.01)] = 0.05,
    use_unicode: bool = True,
):
    if browser:
        url = request.url.remove_query_params("force_browser")
        url_no_wh = url.remove_query_params(["w", "h"])
        separator = "&" if "?" in str(url_no_wh) else "?"
        url_bash_dynamic_wh = f'"{url_no_wh}{separator}w=$(tput cols)&h=$(tput lines)"'
        url_powershell_dynamic_wh = (
            f'"{url_no_wh.include_query_params(use_unicode="false")}&'
            "w=$($Host.UI.RawUI.WindowSize.Width)&"
            'h=$($Host.UI.RawUI.WindowSize.Height)"'
        )
        commands = (
            "please use this website from the terminal by running:\n"
            f'curl -N "{url}"\n\n'
            "for dynamic terminal size in bash:\n"
            f"curl -N {url_bash_dynamic_wh};reset\n\n"
            "for dynamic terminal size in PowerShell:\n"
            f"try{{curl.exe -N {url_powershell_dynamic_wh}}}finally{{Clear-Host}}\n"
        )
        return HTMLResponse(
            "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Christmas Terminal</title></head><body>"
            "<p><a href=\"/web\">Open the browser terminal</a></p>"
            f"<pre>{escape(commands)}</pre></body></html>"
        )
    return terminal_stream(w, h, snowflake_chars, spf, use_unicode)


@app.get("/web", response_class=HTMLResponse)
def web_terminal():
    return HTMLResponse(BROWSER_TERMINAL_HTML)


def terminal_stream(
    w: Annotated[int, Gt(0)] = 80,
    h: Annotated[int, Gt(0)] = 24,
    snowflake_chars: Annotated[str, Query(min_length=1)] = "*.",
    spf: Annotated[float, Ge(0.01)] = 0.05,
    use_unicode: bool = True,
):
    return StreamingResponse(
        tree.main(lambda: (w, h), snowflake_chars, spf, use_unicode),
        media_type="application/octet-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
        },
    )
