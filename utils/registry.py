import json
import os
from typing import Dict, List, Optional

REGISTRY_FILE = "registry.json"


def load_registry() -> Dict[str, dict]:
    if not os.path.exists(REGISTRY_FILE):
        return {}
    with open(REGISTRY_FILE, "r", encoding="utf-8") as handle:
        return json.load(handle)


def save_registry(data: Dict[str, dict]) -> None:
    with open(REGISTRY_FILE, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)


def register_function(
    repo: str,
    name: str,
    file_path: str,
    endpoint: str,
    args: List[str],
    kwonlyargs: List[str],
    vararg: Optional[str],
    kwarg: Optional[str],
) -> None:
    registry = load_registry()
    registry[endpoint] = {
        "repo": repo,
        "name": name,
        "file": file_path,
        "args": args,
        "kwonlyargs": kwonlyargs,
        "vararg": vararg,
        "kwarg": kwarg,
    }
    save_registry(registry)
