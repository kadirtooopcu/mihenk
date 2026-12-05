"""YAML senaryo dosyalarını yükler ve doğrular."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from mihenk.scenarios.models import Scenario


class ScenarioLoadError(Exception):
    pass


class ScenarioLibrary:
    def __init__(self, scenarios: list[Scenario]):
        self._by_key: dict[str, Scenario] = {}
        for sc in scenarios:
            if sc.key in self._by_key:
                raise ScenarioLoadError(f"yinelenen senaryo: {sc.key}")
            self._by_key[sc.key] = sc

    def all(self) -> list[Scenario]:
        return sorted(self._by_key.values(), key=lambda s: s.key)

    def get(self, key: str) -> Scenario | None:
        return self._by_key.get(key)

    def __len__(self) -> int:
        return len(self._by_key)


def load_file(path: Path) -> Scenario:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        return Scenario.model_validate(data)
    except (yaml.YAMLError, ValidationError) as exc:
        raise ScenarioLoadError(f"{path}: {exc}") from exc


def load_scenarios(directory: Path) -> ScenarioLibrary:
    if not directory.is_dir():
        raise ScenarioLoadError(f"senaryo dizini bulunamadı: {directory}")
    files = sorted(p for p in directory.rglob("*.y*ml") if p.suffix in {".yaml", ".yml"})
    return ScenarioLibrary([load_file(p) for p in files])
