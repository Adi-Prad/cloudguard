"""Scenario loading with a hard boundary between observable state and labels.

The evaluation only means something if the system under test cannot see the
answer.  Every scenario file therefore separates:

* ``resources``      - observable configuration, handed to the detector
* ``_breaks_if``     - ground-truth impact map, **stripped** before the graph is
                       built and retained only by the evaluator
* ``ground_truth``   - the expected finding set

:func:`load` asserts that no private (``_``-prefixed) key survives into the
graph.  ``tests/test_no_label_leakage.py`` re-checks this invariant, because a
silent regression here would invalidate every published number.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from .model import CloudGraph, Resource


class ScenarioError(Exception):
    """Raised when a scenario file is malformed or leaks labels."""


@dataclass
class Scenario:
    name: str
    description: str
    graph: CloudGraph
    expected: set[tuple[str, str]]
    breaks_if: dict[str, dict[str, str]] = field(default_factory=dict)
    path: str | None = None

    @property
    def advisory_expected(self) -> set[tuple[str, str]]:
        return self.expected

    def impact_of(self, resource_id: str, changed_paths: Iterable[str]) -> str | None:
        """Return the ground-truth outage reason if a change is destructive.

        Prefix matching in both directions: changing ``properties.ingress``
        affects a declared break on ``properties.ingress.0`` and vice versa.
        """
        declared = self.breaks_if.get(resource_id) or {}
        for path in changed_paths:
            for break_path, reason in declared.items():
                if path == break_path or path.startswith(break_path + ".") or break_path.startswith(path + "."):
                    return reason
        return None

    def summary(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "resources": len(self.graph.resources),
            "expected_findings": len(self.expected),
            "impact_prone_resources": len(self.breaks_if),
        }


def _strip_private(resource: dict[str, Any], scenario_name: str) -> dict[str, Any]:
    cleaned = {k: v for k, v in resource.items() if not str(k).startswith("_")}
    leaked = set(resource) - set(cleaned)
    if leaked and not leaked <= {"_breaks_if", "_note"}:
        raise ScenarioError(
            f"{scenario_name}: unexpected private keys {sorted(leaked)}; "
            "only _breaks_if and _note may be used for labels"
        )
    return cleaned


def load(path: str | Path) -> Scenario:
    path = Path(path)
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)

    name = data.get("name") or path.stem
    resources: list[Resource] = []
    breaks_if: dict[str, dict[str, str]] = {}

    for raw in data.get("resources", []):
        cleaned = _strip_private(raw, name)
        res = Resource(
            id=cleaned["id"],
            type=cleaned["type"],
            properties=cleaned.get("properties") or {},
            tags=cleaned.get("tags") or {},
            provider=cleaned.get("provider", "aws"),
            region=cleaned.get("region", "eu-west-1"),
        )
        resources.append(res)
        if raw.get("_breaks_if"):
            breaks_if[res.id] = dict(raw["_breaks_if"])

    graph = CloudGraph(resources)

    # ---- label-leakage invariant -------------------------------------------
    for res in graph.resources.values():
        for key in res.properties:
            if str(key).startswith("_"):
                raise ScenarioError(
                    f"{name}: private key {key!r} leaked into the observable "
                    f"graph for resource {res.id!r}"
                )

    truth = data.get("ground_truth") or {}
    expected = {
        (item["rule_id"], item["resource_id"]) for item in truth.get("expected_findings", [])
    }
    for rid in {r for _, r in expected} | set(breaks_if):
        if rid not in graph.resources:
            raise ScenarioError(f"{name}: ground truth references unknown resource {rid!r}")

    return Scenario(
        name=name,
        description=data.get("description", ""),
        graph=graph,
        expected=expected,
        breaks_if=breaks_if,
        path=str(path),
    )


def load_all(directory: str | Path) -> list[Scenario]:
    files = sorted(Path(directory).glob("*.json"))
    return [load(f) for f in files]
