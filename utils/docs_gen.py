import yaml

from utils.registry import load_registry


def _request_schema(info):
    return {
        "type": "object",
        "properties": {
            "file": {"type": "string"},
            "function": {"type": "string"},
            "args": {"type": "array", "items": {"type": "string"}},
            "kwargs": {"type": "object", "additionalProperties": True},
        },
        "required": ["file", "function"],
        "description": "Function invocation payload.",
        "x-function-args": info.get("args", []),
        "x-function-kwonlyargs": info.get("kwonlyargs", []),
        "x-function-vararg": info.get("vararg"),
        "x-function-kwarg": info.get("kwarg"),
    }


def generate_openapi() -> None:
    registry = load_registry()
    paths = {}
    for endpoint, info in sorted(registry.items()):
        paths[f"/{endpoint}"] = {
            "post": {
                "summary": f"Invoke `{info['name']}` from {info['repo']}",
                "operationId": f"invoke_{endpoint}",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": _request_schema(info)
                        }
                    },
                },
                "responses": {"200": {"description": "Function result"}},
            }
        }

    spec = {
        "openapi": "3.0.0",
        "info": {"title": "GH2API", "version": "1.0"},
        "paths": paths,
    }

    with open("openapi.yml", "w", encoding="utf-8") as handle:
        yaml.dump(spec, handle, sort_keys=False)
