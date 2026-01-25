import ast
import json
import os
import subprocess
import sys
from typing import Dict, List

import yaml

from utils.dashboard import update_readme_dashboard
from utils.docs_gen import generate_openapi
from utils.hyperlog import log_event
from utils.registry import register_function


def _clone_repo(repo_url: str, repo_dir: str) -> None:
    if os.path.exists(repo_dir):
        return
    subprocess.run(["git", "clone", repo_url, repo_dir], check=True)


def _discover_functions(repo_dir: str) -> List[Dict[str, object]]:
    functions: List[Dict[str, object]] = []
    for root, _, files in os.walk(repo_dir):
        for filename in files:
            if not filename.endswith(".py"):
                continue
            file_path = os.path.join(root, filename)
            with open(file_path, "r", encoding="utf-8") as handle:
                code = handle.read()
            try:
                tree = ast.parse(code)
            except SyntaxError:
                continue
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if node.name.startswith("__"):
                        continue
                    functions.append(
                        {
                            "name": node.name,
                            "file": file_path,
                            "args": [arg.arg for arg in node.args.args],
                            "kwonlyargs": [arg.arg for arg in node.args.kwonlyargs],
                            "vararg": node.args.vararg.arg if node.args.vararg else None,
                            "kwarg": node.args.kwarg.arg if node.args.kwarg else None,
                        }
                    )
    return functions


def _unique_endpoint(base: str, used: Dict[str, int]) -> str:
    if base not in used:
        used[base] = 1
        return base
    used[base] += 1
    return f"{base}_{used[base]}"


def _write_codapi_config(endpoints: List[Dict[str, str]]) -> None:
    config = {
        "endpoints": [
            {
                "path": "/deploy",
                "command": "python3 deploy_repo.py",
                "method": "POST",
            },
            *endpoints,
        ]
    }
    with open("codapi.yml", "w", encoding="utf-8") as handle:
        yaml.dump(config, handle, sort_keys=False)


def main() -> None:
    payload = json.loads(sys.stdin.read() or "{}")
    repo = payload.get("repo")
    if not repo:
        print(json.dumps({"error": "Missing 'repo' field"}))
        return

    repo_name = repo.rstrip("/").split("/")[-1].replace(".git", "")
    _clone_repo(repo, repo_name)
    functions = _discover_functions(repo_name)

    endpoints: List[Dict[str, str]] = []
    used_paths: Dict[str, int] = {}
    for function in functions:
        path = _unique_endpoint(function["name"], used_paths)
        register_function(
            repo,
            function["name"],
            function["file"],
            path,
            function["args"],
            function["kwonlyargs"],
            function["vararg"],
            function["kwarg"],
        )
        endpoints.append(
            {
                "path": f"/{path}",
                "command": "python3 run_func.py",
                "method": "POST",
            }
        )

    _write_codapi_config(endpoints)
    generate_openapi()
    update_readme_dashboard()
    log_event(
        "deploy_complete",
        {
            "repo": repo,
            "functions": len(endpoints),
            "endpoints": [endpoint["path"] for endpoint in endpoints],
        },
    )

    print(
        json.dumps(
            {
                "message": f"Deployed {len(endpoints)} functions!",
                "endpoints": [endpoint["path"] for endpoint in endpoints],
            }
        )
    )


if __name__ == "__main__":
    main()
