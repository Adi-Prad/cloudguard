"""Normalised cloud resource model and dependency graph.

Everything downstream (detection, risk scoring, remediation) operates on this
provider-neutral representation.  Adapters are responsible for translating
provider-specific payloads (Terraform plan JSON, AWS Describe* output, or a
static fixture) into ``Resource`` objects.

Design note for the thesis: the model deliberately keeps ``properties`` as a
plain nested ``dict``.  Policy expressions then never need to touch live SDK
objects, which keeps the evaluation sandbox side-effect free.
"""

from __future__ import annotations

import copy
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Any, Iterable

MISSING = object()

#: Property keys that make a resource reachable from the public internet.
#: Used to derive the ``exposure`` risk factor without rule-specific logic.
PUBLIC_MARKERS = (
    "publicly_accessible",
    "associate_public_ip_address",
    "public_endpoint",
    "publicly_readable",
)


def get_path(obj: Any, path: str, default: Any = None) -> Any:
    """Resolve a dotted path such as ``properties.public_access_block.enabled``.

    Returns ``default`` for any missing segment instead of raising, so rules can
    read optional attributes without defensive guards.
    """
    cur = obj
    for part in path.split("."):
        if cur is None:
            return default
        if isinstance(cur, dict):
            if part not in cur:
                return default
            cur = cur[part]
        elif isinstance(cur, (list, tuple)):
            try:
                cur = cur[int(part)]
            except (ValueError, IndexError):
                return default
        else:
            return default
    return cur


def set_path(obj: dict, path: str, value: Any) -> None:
    """Assign ``value`` at a dotted path, creating intermediate dicts."""
    parts = path.split(".")
    cur = obj
    for part in parts[:-1]:
        nxt = cur.get(part)
        if not isinstance(nxt, dict):
            nxt = {}
            cur[part] = nxt
        cur = nxt
    cur[parts[-1]] = value


def delete_path(obj: dict, path: str) -> bool:
    """Delete a dotted path.  Returns True if something was removed."""
    parts = path.split(".")
    cur: Any = obj
    for part in parts[:-1]:
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, (list, tuple)):
            try:
                cur = cur[int(part)]
            except (ValueError, IndexError):
                return False
        else:
            return False
    if isinstance(cur, dict) and parts[-1] in cur:
        del cur[parts[-1]]
        return True
    if isinstance(cur, list):
        try:
            cur.pop(int(parts[-1]))
            return True
        except (ValueError, IndexError):
            return False
    return False


@dataclass
class Resource:
    """A single cloud resource in normalised form."""

    id: str
    type: str
    properties: dict[str, Any] = field(default_factory=dict)
    tags: dict[str, Any] = field(default_factory=dict)
    provider: str = "aws"
    region: str = "eu-west-1"

    @property
    def name(self) -> str:
        return str(self.properties.get("name", self.id))

    def get(self, path: str, default: Any = None) -> Any:
        return get_path(self.properties, path, default)

    def clone(self) -> "Resource":
        return copy.deepcopy(self)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "provider": self.provider,
            "region": self.region,
            "properties": self.properties,
            "tags": self.tags,
        }


@dataclass
class Edge:
    source: str  # the resource holding the reference
    target: str  # the referenced resource
    kind: str = "references"


class CloudGraph:
    """Resource container with a reverse-reference index.

    The reverse index is what makes graph-aware risk scoring possible: it
    answers "how many other resources depend on this one?" which is the single
    strongest predictor of a remediation-induced outage in our evaluation.
    """

    def __init__(self, resources: Iterable[Resource] = ()) -> None:
        self.resources: dict[str, Resource] = {}
        self.edges: list[Edge] = []
        self._reverse: dict[str, set[str]] = defaultdict(set)
        for r in resources:
            self.resources[r.id] = r
        self.rebuild()

    # ------------------------------------------------------------------ index
    def rebuild(self) -> None:
        self._reverse = defaultdict(set)
        self.edges = []
        for rid, res in self.resources.items():
            refs = res.properties.get("references") or []
            if isinstance(refs, str):
                refs = [refs]
            for ref in refs:
                if ref in self.resources and ref != rid:
                    self._reverse[ref].add(rid)
                    self.edges.append(Edge(source=rid, target=ref))

    def add(self, resource: Resource) -> None:
        self.resources[resource.id] = resource
        self.rebuild()

    def by_id(self, rid: str) -> Resource | None:
        return self.resources.get(rid)

    def of_type(self, *types: str) -> list[Resource]:
        wanted = set(types)
        return [r for r in self.resources.values() if not wanted or r.type in wanted]

    # ------------------------------------------------------------- traversal
    def dependents(self, rid: str) -> set[str]:
        """Immediate resources that reference ``rid``."""
        return set(self._reverse.get(rid, ()))

    def fan_in(self, rid: str) -> int:
        return len(self._reverse.get(rid, ()))

    def transitive_dependents(self, rid: str) -> set[str]:
        seen: set[str] = set()
        queue = deque(self.dependents(rid))
        while queue:
            cur = queue.popleft()
            if cur in seen:
                continue
            seen.add(cur)
            queue.extend(self._reverse.get(cur, ()))
        return seen

    def blast_radius(self, rid: str) -> int:
        """Number of resources affected if ``rid`` becomes unusable."""
        return len(self.transitive_dependents(rid))

    # -------------------------------------------------------------- exposure
    def exposure_signals(self, rid: str) -> list[str]:
        """Observable indicators that ``rid`` is reachable from the internet.

        Used only as a *risk* signal.  Detection rules never rely on this, so a
        change here cannot silently alter measured precision/recall.
        """
        res = self.resources.get(rid)
        if res is None:
            return []
        out: list[str] = []
        for marker in PUBLIC_MARKERS:
            if res.properties.get(marker) is True:
                out.append(marker)

        acl = res.properties.get("acl")
        if isinstance(acl, str) and "public" in acl:
            out.append("acl:" + acl)

        for rule in _iter_ingress(res.properties.get("ingress") or []):
            if _rule_is_open(rule):
                out.append(f"ingress:{_rule_port_label(rule)}")

        policy = res.properties.get("policy")
        if isinstance(policy, dict) and policy.get("principal") == "*":
            out.append("policy:principal-*")

        return out

    def is_exposed(self, rid: str) -> bool:
        return bool(self.exposure_signals(rid))

    def snapshot(self) -> dict[str, Any]:
        return {rid: r.clone() for rid, r in self.resources.items()}

    def restore(self, snap: dict[str, Any]) -> None:
        self.resources = {rid: r.clone() for rid, r in snap.items()}
        self.rebuild()

    def copy(self) -> "CloudGraph":
        g = CloudGraph()
        g.resources = {rid: r.clone() for rid, r in self.resources.items()}
        g.rebuild()
        return g


def _iter_ingress(rules: Any) -> list[dict]:
    out = []
    for rule in rules or []:
        if isinstance(rule, dict):
            out.append(rule)
    return out


def _rule_is_open(rule: dict) -> bool:
    for cidr in rule.get("cidr_blocks") or []:
        if isinstance(cidr, str) and cidr in ("0.0.0.0/0", "::/0"):
            return True
    for cidr in rule.get("ipv6_cidr_blocks") or []:
        if isinstance(cidr, str) and cidr == "::/0":
            return True
    return False


def _rule_port_label(rule: dict) -> str:
    frm = rule.get("from_port")
    to = rule.get("to_port")
    if frm is None and to is None:
        return "all"
    if frm == to:
        return str(frm)
    return f"{frm}-{to}"
