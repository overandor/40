import ast
import json
import os
import subprocess
import sys
from typing import Dict, List

import yaml

from utils.hyperlog import log_event


def _clone_repo(repo_url: str, repo_dir: str) -> None:
    if os.path.exists(repo_dir):
        return
    subprocess.run(["git", "clone", repo_url, repo_dir], check=True)


def _discover_functions(repo_dir: str) -> List[Dict[str, str]]:
    functions: List[Dict[str, str]] = []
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


def _request_schema(function: Dict[str, str]) -> Dict[str, object]:
    properties: Dict[str, object] = {
        "file": {"type": "string"},
        "function": {"type": "string"},
        "args": {
            "type": "array",
            "items": {"type": "string"},
        },
        "kwargs": {
            "type": "object",
            "additionalProperties": True,
        },
    }

    return {
        "type": "object",
        "properties": properties,
        "required": ["file", "function"],
        "description": "Function invocation payload.",
        "x-function-args": function["args"],
        "x-function-kwonlyargs": function["kwonlyargs"],
        "x-function-vararg": function["vararg"],
        "x-function-kwarg": function["kwarg"],
    }


def _build_openapi(repo: str, functions: List[Dict[str, str]]) -> Dict[str, object]:
    paths: Dict[str, object] = {}
    used_paths: Dict[str, int] = {}

    for function in functions:
        base = function["name"]
        if base not in used_paths:
            used_paths[base] = 1
            path = base
        else:
            used_paths[base] += 1
            path = f"{base}_{used_paths[base]}"

        paths[f"/{path}"] = {
            "post": {
                "summary": f"Invoke `{function['name']}` from {repo}",
                "operationId": f"invoke_{path}",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": _request_schema(function)
                        }
                    },
                },
                "responses": {"200": {"description": "Function result"}},
            }
        }

    return {
        "openapi": "3.0.0",
        "info": {"title": "GH2API", "version": "1.0"},
        "paths": paths,
    }


def main() -> None:
    payload = json.loads(sys.stdin.read() or "{}")
    repo = payload.get("repo")
    if not repo:
        print(json.dumps({"error": "Missing 'repo' field"}))
        return

    repo_name = repo.rstrip("/").split("/")[-1].replace(".git", "")
    _clone_repo(repo, repo_name)
    functions = _discover_functions(repo_name)
    spec = _build_openapi(repo, functions)

    log_event(
        "spec_generated",
        {
            "repo": repo,
            "functions": len(functions),
        },
    )
    print(yaml.dump(spec, sort_keys=False))


if __name__ == "__main__":
    main()
