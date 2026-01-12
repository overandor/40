import importlib.util
import json
import sys
from typing import Any, Dict


def _load_module(file_path: str):
    spec = importlib.util.spec_from_file_location("codapi_mod", file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    payload: Dict[str, Any] = json.loads(sys.stdin.read() or "{}")
    file_path = payload.get("file")
    function_name = payload.get("function")
    args = payload.get("args", [])
    kwargs = payload.get("kwargs", {})

    if not file_path or not function_name:
        print(json.dumps({"error": "Missing 'file' or 'function'"}))
        return

    try:
        module = _load_module(file_path)
        func = getattr(module, function_name)
        result = func(*args, **kwargs)
        print(json.dumps({"result": result}))
    except Exception as exc:
        print(json.dumps({"error": str(exc)}))


if __name__ == "__main__":
    main()
