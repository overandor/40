import yaml

from utils.registry import load_registry


def generate_openapi() -> None:
    registry = load_registry()
    paths = {}
    for endpoint, info in sorted(registry.items()):
        paths[f"/{endpoint}"] = {
            "post": {
                "summary": f"Invoke `{info['name']}` from {info['repo']}",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"type": "object"}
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
