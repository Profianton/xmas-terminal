import json
import os
import pathlib
from typing import Any

from pydantic import BaseModel


class config(BaseModel):
    class SentryConfig(BaseModel):
        backend_config: dict | None = None
        frontend_url: str | None = None

    sentry: SentryConfig = SentryConfig()

    is_prod: bool = False

    live_reload: bool = False

    fastapi_options: dict[str, Any] = {}


# Set ENV_FILE_PATH to keep writable configuration outside an immutable source tree.
env_file_path = pathlib.Path(
    os.environ.get("ENV_FILE_PATH", pathlib.Path(__file__).parent / "env.json")
).expanduser()
schema_file_path = env_file_path.with_name("env.generated.schema.json")


def write_schema():
    schema_file_path.parent.mkdir(parents=True, exist_ok=True)
    with schema_file_path.open("w") as f:
        json.dump(config.model_json_schema(), f)


def load_env():
    env_file_path.parent.mkdir(parents=True, exist_ok=True)
    if not schema_file_path.exists():
        write_schema()
    if env_file_path.exists():
        with env_file_path.open("r") as f:
            d = json.load(f)
    else:
        d = {}

    env = config.model_validate(d)
    should_be_dict = {
        "$schema": schema_file_path.name,
        **env.model_dump(),
    }
    if should_be_dict != d:
        with env_file_path.open("w") as f:
            json.dump(
                should_be_dict,
                f,
                indent="\t",
            )

    return env


env = load_env()

if __name__ == "__main__":
    write_schema()
