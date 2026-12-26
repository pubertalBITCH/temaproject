"""GitHub R&D-радар и поисковик скиллов KOSMODROM (СЭР ВИЖН v2.0).

Перед написанием нового модуля ищет готовые open-source решения, библиотеки
и MCP-серверы через GitHub Search API с фильтрацией по звёздам и лицензии.
"""
from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any


@dataclass
class RepoHit:
    full_name: str
    stars: int
    language: str
    license_name: str
    url: str
    description: str


def rank_github_items(items: list[dict[str, Any]], min_stars: int = 20, limit: int = 3) -> list[RepoHit]:
    """Фильтрует и ранжирует репозитории по популярности и наличию лицензии."""
    hits: list[RepoHit] = []
    for item in items:
        if item.get("archived") or item.get("disabled"):
            continue
        stars = int(item.get("stargazers_count") or 0)
        if stars < min_stars:
            continue
        lic = item.get("license") or {}
        lic_name = str(lic.get("spdx_id") or lic.get("name") or "NONE")
        hits.append(
            RepoHit(
                full_name=str(item.get("full_name") or ""),
                stars=stars,
                language=str(item.get("language") or "-"),
                license_name=lic_name,
                url=str(item.get("html_url") or ""),
                description=str(item.get("description") or "").strip()[:140],
            )
        )
    hits.sort(key=lambda h: (h.license_name != "NONE", h.stars), reverse=True)
    return hits[:limit]


def search_github_solutions(query: str, *, min_stars: int = 20, limit: int = 3, timeout: float = 6.0) -> list[RepoHit]:
    """Ищет топ-N готовых решений на GitHub по текстовому запросу."""
    q = urllib.parse.quote(query.strip())
    url = f"https://github.com{q}&sort=stars&order=desc&per_page=15"
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "KOSMODROM-Radar/2.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception:
        return []
    return rank_github_items(payload.get("items") or [], min_stars=min_stars, limit=limit)


def format_radar_markdown(query: str, hits: list[RepoHit]) -> str:
    """Форматирует найденные решения с 5 тегами-синонимами для BACKLOG.md."""
    if not hits:
        return f"### R&D-радар: `{query}` — готовых решений не найдено (#radar #github #research #skills #oss)\n"
    lines = [f"### R&D-радар: `{query}` (#radar #github #research #skills #oss)"]
    for idx, h in enumerate(hits, 1):
        lines.append(f"{idx}. **[{h.full_name}]({h.url})** — ★{h.stars} | `{h.language}` | Лицензия: `{h.license_name}` — {h.description}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print("Usage: python core/github_radar.py <search query>")
        return 1
    query = " ".join(args)
    hits = search_github_solutions(query)
    print(format_radar_markdown(query, hits))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())