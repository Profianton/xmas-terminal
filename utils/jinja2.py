import os
import pathlib
from jinja2.environment import Environment
from jinja2 import FunctionLoader
import re
from fastapi.templating import Jinja2Templates as FastapiJinja2Templates


def template_loader(dir: pathlib.Path):
    def loader(name):
        filepath = dir.absolute() / name
        with open(filepath) as f:
            d = f.read()

        def replace(match: re.Match):
            relative_match_name = match.groups()[0]
            return f"{{% include '{filepath.parent / relative_match_name}' %}}"

        d = re.sub("{% include '([^'\"]*)' %}", replace, d)
        mtime = os.path.getmtime(filepath)

        def uptodate() -> bool:
            try:
                return os.path.getmtime(filepath) == mtime
            except OSError:
                return False

        return d, filepath, uptodate

    return loader


class Jinja2Templates(FastapiJinja2Templates):
    def __init__(self, directory: str | pathlib.Path):
        super().__init__(
            env=Environment(
                loader=FunctionLoader(template_loader(pathlib.Path(directory))),
            )
        )
