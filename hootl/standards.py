"""品質の決まり（standards/）。実装・削る・レビュー・見た目のプロンプトに差し込み、文言の機械チェックに使う。

hootl 側の standards/*.md が全アプリ共通。アプリの docs/standards/*.md があれば、その後ろに足す（アプリだけの決まり）。
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from .config import Config

ROOT = Path(__file__).resolve().parent.parent / "standards"
PARTS = {"code": "code.md", "writing": "writing.md", "ui": "ui.md"}


def text(cfg: Config, parts: tuple[str, ...] = ("code", "writing", "ui")) -> str:
    out = []
    for key in parts:
        f = ROOT / PARTS[key]
        if f.exists():
            out.append(f.read_text(encoding="utf-8").strip())
        local = cfg.repo / "docs" / "standards" / PARTS[key]
        if local.exists():
            out.append(f"## このアプリだけの決まり（{PARTS[key]}）\n\n" + local.read_text(encoding="utf-8").strip())
    return "\n\n---\n\n".join(out)


def slop_patterns(cfg: Config) -> list[tuple[re.Pattern[str], str]]:
    files = [ROOT / "slop.toml", cfg.repo / "docs" / "standards" / "slop.toml"]
    out = []
    for f in files:
        if f.exists():
            for row in tomllib.loads(f.read_text(encoding="utf-8")).get("pattern", []):
                out.append((re.compile(row["re"]), row.get("why", "")))
    return out
