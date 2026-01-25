from typing import Dict

from utils.registry import load_registry

DASHBOARD_START = "<!-- DASHBOARD:START -->"
DASHBOARD_END = "<!-- DASHBOARD:END -->"


def _calculate_stats() -> Dict[str, int]:
    registry = load_registry()
    repos = {entry.get("repo") for entry in registry.values() if entry.get("repo")}
    return {
        "repos": len(repos),
        "functions": len(registry),
        "endpoints": len(registry),
    }


def _render_dashboard(stats: Dict[str, int]) -> str:
    lines = [
        DASHBOARD_START,
        "GH2API Dashboard",
        f"repos_converted: {stats['repos']}",
        f"functions_discovered: {stats['functions']}",
        f"endpoints_generated: {stats['endpoints']}",
        DASHBOARD_END,
    ]
    return "\n".join(lines)


def update_readme_dashboard(readme_path: str = "Readme.md") -> None:
    stats = _calculate_stats()
    dashboard_block = _render_dashboard(stats)

    try:
        with open(readme_path, "r", encoding="utf-8") as handle:
            content = handle.read()
    except FileNotFoundError:
        content = ""

    if DASHBOARD_START in content and DASHBOARD_END in content:
        prefix, rest = content.split(DASHBOARD_START, 1)
        _, suffix = rest.split(DASHBOARD_END, 1)
        new_content = prefix.rstrip() + "\n" + dashboard_block + "\n" + suffix.lstrip()
    else:
        new_content = content.rstrip() + "\n" + dashboard_block + "\n"

    with open(readme_path, "w", encoding="utf-8") as handle:
        handle.write(new_content)
