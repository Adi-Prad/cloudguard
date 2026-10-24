"""A tiny, sandboxed expression language for policy-as-code rules.

Why not ``eval``/``exec``?  Rules are data, not code.  A misconfiguration
detector that executes arbitrary Python from a YAML file is trivially
weaponisable (an attacker who can write a rule gets code execution on the
scanner host, which holds cloud credentials).  We therefore parse the rule with
:mod:`ast` and interpret only a whitelisted subset of nodes.

Allowed syntax
--------------
* literals: strings, numbers, ``True`` / ``False`` / ``None``, lists, dicts
* comparisons: ``==  !=  <  <=  >  >=  in  not in``
* boolean logic: ``and  or  not``, chained comparisons
* arithmetic: ``+  -  *  /  //  %``
* attribute access used as **dict key lookup only** (never ``getattr``)
* subscripts ``values[0]`` / ``config["key"]``
* parenthesised and conditional expressions
* calls to a fixed set of pure helper functions

Anything else (comprehensions, lambdas, imports, ``__dunder__`` names, calls to
non-whitelisted names) raises :class:`PolicyError` at compile time, so a bad
rule fails loudly during loading rather than at scoring time.
"""

from __future__ import annotations

import ast
import ipaddress
import operator
import re
from typing import Any, Callable

__all__ = [
    "PolicyError",
    "compile_expression",
    "evaluate",
    "HELPERS",
    "CONTEXT_CALLABLES",
    "ALLOWED_CALLS",
]


class PolicyError(Exception):
    """Raised when a policy expression is invalid or uses forbidden syntax."""


# --------------------------------------------------------------------- helpers
def _as_list(value: Any) -> list:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return list(value)
    return [value]


def public_cidrs(value: Any) -> list[str]:
    """Return the entries of ``value`` that route the whole internet."""
    out = []
    for item in _as_list(value):
        if isinstance(item, str) and item in ("0.0.0.0/0", "::/0"):
            out.append(item)
    return out


def any_public_cidr(value: Any) -> bool:
    return bool(public_cidrs(value))


def cidr_covers(block: str, target: str) -> bool:
    """True if ``target`` (an IP or CIDR) is inside ``block``."""
    try:
        return ipaddress.ip_address(target) in ipaddress.ip_network(block, strict=False)
    except ValueError:
        try:
            return ipaddress.ip_network(target, strict=False).subnet_of(
                ipaddress.ip_network(block, strict=False)
            )
        except (ValueError, AttributeError):
            return False


def matches(value: Any, pattern: str) -> bool:
    return isinstance(value, str) and re.search(pattern, value) is not None


def lower(value: Any) -> str:
    return value.lower() if isinstance(value, str) else ""


def upper(value: Any) -> str:
    return value.upper() if isinstance(value, str) else ""


def truthy(value: Any) -> bool:
    return bool(value)


def count(items: Any) -> int:
    return len(_as_list(items))


def any_endswith(items: Any, suffix: str) -> bool:
    return any(str(i).endswith(suffix) for i in _as_list(items))


def any_startswith(items: Any, prefix: str) -> bool:
    return any(str(i).startswith(prefix) for i in _as_list(items))


# --------------------------------------------------- domain helper library
def _rules(value: Any) -> list[dict]:
    return [r for r in _as_list(value) if isinstance(r, dict)]


def port_open_to_internet(rules: Any, port: int) -> bool:
    """True if any rule exposes ``port`` to ``0.0.0.0/0`` or ``::/0``.

    Handles the three AWS idioms for "all ports": omitted ``from_port``/
    ``to_port``, explicit ``0-65535``, and ``ip_protocol = -1``.
    """
    for rule in _rules(rules):
        if not _open_cidr(rule):
            continue
        frm, to = rule.get("from_port"), rule.get("to_port")
        if frm is None and to is None:
            return True
        if rule.get("ip_protocol") == "-1":
            return True
        try:
            if int(frm) <= port <= int(to):
                return True
        except (TypeError, ValueError):
            continue
    return False


def internet_open_all_ports(rules: Any) -> bool:
    for rule in _rules(rules):
        if not _open_cidr(rule):
            continue
        frm, to = rule.get("from_port"), rule.get("to_port")
        if frm is None and to is None:
            return True
        if rule.get("ip_protocol") == "-1":
            return True
        try:
            if int(frm) <= 0 and int(to) >= 65535:
                return True
        except (TypeError, ValueError):
            continue
    return False


def _open_cidr(rule: dict) -> bool:
    return bool(public_cidrs(rule.get("cidr_blocks"))) or bool(
        public_cidrs(rule.get("ipv6_cidr_blocks"))
    )


def has_public_ingress(rules: Any) -> bool:
    return any(_open_cidr(r) for r in _rules(rules))


def has_public_egress(rules: Any) -> bool:
    return has_public_ingress(rules)


def has_wildcard_statement(statements: Any) -> bool:
    """Any statement granting all actions on all resources."""
    for stmt in _rules(statements):
        if stmt.get("effect", "Allow") != "Allow":
            continue
        actions = [str(a) for a in _as_list(stmt.get("actions"))]
        resources = [str(r) for r in _as_list(stmt.get("resources"))]
        if "*" in actions and "*" in resources:
            return True
    return False


def has_wildcard_principal(statements: Any) -> bool:
    """Any statement trusting every AWS account (unconstrained trust policy)."""
    for stmt in _rules(statements):
        if stmt.get("effect", "Allow") != "Allow":
            continue
        principals = [str(p) for p in _as_list(stmt.get("principals"))]
        if "*" in principals and not stmt.get("conditions"):
            return True
    return False


_SECRET_HINTS = ("password", "secret", "token", "api_key", "apikey", "private_key")


def has_plaintext_secret(env: Any) -> bool:
    """Heuristic: an env var whose *name* implies a credential, with a literal value."""
    if not isinstance(env, dict):
        return False
    for name, value in env.items():
        if not isinstance(value, str) or not value:
            continue
        if any(hint in str(name).lower() for hint in _SECRET_HINTS):
            return True
    return False


def public_access_block_enabled(pab: Any) -> bool:
    """All four S3 Block Public Access switches on."""
    if not isinstance(pab, dict):
        return False
    return all(
        pab.get(k) is True
        for k in (
            "block_public_acls",
            "ignore_public_acls",
            "block_public_policy",
            "restrict_public_buckets",
        )
    )


HELPERS: dict[str, Callable[..., Any]] = {
    "port_open_to_internet": port_open_to_internet,
    "internet_open_all_ports": internet_open_all_ports,
    "has_public_ingress": has_public_ingress,
    "has_public_egress": has_public_egress,
    "has_wildcard_statement": has_wildcard_statement,
    "has_wildcard_principal": has_wildcard_principal,
    "has_plaintext_secret": has_plaintext_secret,
    "public_access_block_enabled": public_access_block_enabled,
    "len": len,
    "sum": sum,
    "min": min,
    "max": max,
    "abs": abs,
    "sorted": sorted,
    "count": count,
    "any": any,
    "all": all,
    "public_cidrs": public_cidrs,
    "any_public_cidr": any_public_cidr,
    "cidr_covers": cidr_covers,
    "matches": matches,
    "lower": lower,
    "upper": upper,
    "truthy": truthy,
    "any_endswith": any_endswith,
    "any_startswith": any_startswith,
}

#: Callables the detection engine binds per evaluation (graph traversal and
#: resource facts).  Declared here so the whitelist can be enforced *statically*
#: at rule-load time instead of only when a rule happens to be evaluated.
CONTEXT_CALLABLES = frozenset(
    {
        "dependents",
        "fan_in",
        "blast_radius",
        "exposed",
        "exposure_signals",
        "resources_of_type",
    }
)

ALLOWED_CALLS = frozenset(HELPERS) | CONTEXT_CALLABLES

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}

_CMP_OPS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda a, b: a in b,
    ast.NotIn: lambda a, b: a not in b,
    ast.Is: operator.is_,
    ast.IsNot: operator.is_not,
}


def _key_lookup(obj: Any, key: str) -> Any:
    """Attribute access is *only* ever a dict lookup.

    This is the one place where the safe subset could leak into Python object
    internals, so it refuses to touch anything that is not a mapping.
    """
    if key.startswith("__"):
        raise PolicyError(f"dunder attribute access is forbidden: {key!r}")
    if isinstance(obj, dict):
        return obj.get(key)
    return None


class _Interpreter(ast.NodeVisitor):
    def __init__(self, context: dict[str, Any]) -> None:
        self.context = context

    def visit_Expression(self, node: ast.Expression) -> Any:
        return self.visit(node.body)

    def visit_Constant(self, node: ast.Constant) -> Any:
        return node.value

    def visit_Name(self, node: ast.Name) -> Any:
        if node.id in self.context:
            return self.context[node.id]
        if node.id in ("True", "False", "None"):
            return {"True": True, "False": False, "None": None}[node.id]
        raise PolicyError(f"unknown name: {node.id!r}")

    def visit_Attribute(self, node: ast.Attribute) -> Any:
        return _key_lookup(self.visit(node.value), node.attr)

    def visit_Subscript(self, node: ast.Subscript) -> Any:
        container = self.visit(node.value)
        key = self.visit(node.slice)
        try:
            if isinstance(container, dict):
                return container.get(key)
            if isinstance(container, (list, tuple, str)):
                return container[key]
        except (IndexError, KeyError, TypeError):
            return None
        return None

    def visit_List(self, node: ast.List) -> list:
        return [self.visit(e) for e in node.elts]

    def visit_Tuple(self, node: ast.Tuple) -> tuple:
        return tuple(self.visit(e) for e in node.elts)

    def visit_Set(self, node: ast.Set) -> set:
        return {self.visit(e) for e in node.elts}

    def visit_Dict(self, node: ast.Dict) -> dict:
        return {self.visit(k): self.visit(v) for k, v in zip(node.keys, node.values)}

    def visit_UnaryOp(self, node: ast.UnaryOp) -> Any:
        operand = self.visit(node.operand)
        if isinstance(node.op, ast.Not):
            return not operand
        if isinstance(node.op, ast.USub):
            return -operand
        if isinstance(node.op, ast.UAdd):
            return +operand
        raise PolicyError(f"unsupported unary operator: {type(node.op).__name__}")

    def visit_BoolOp(self, node: ast.BoolOp) -> Any:
        if isinstance(node.op, ast.And):
            result: Any = True
            for value in node.values:
                result = self.visit(value)
                if not result:
                    return result
            return result
        result = False
        for value in node.values:
            result = self.visit(value)
            if result:
                return result
        return result

    def visit_Compare(self, node: ast.Compare) -> bool:
        left = self.visit(node.left)
        for op, comparator in zip(node.ops, node.comparators):
            right = self.visit(comparator)
            handler = _CMP_OPS.get(type(op))
            if handler is None:
                raise PolicyError(f"unsupported comparison: {type(op).__name__}")
            if not handler(left, right):
                return False
            left = right
        return True

    def visit_BinOp(self, node: ast.BinOp) -> Any:
        handler = _BIN_OPS.get(type(node.op))
        if handler is None:
            raise PolicyError(f"unsupported binary operator: {type(node.op).__name__}")
        return handler(self.visit(node.left), self.visit(node.right))

    def visit_IfExp(self, node: ast.IfExp) -> Any:
        return self.visit(node.body) if self.visit(node.test) else self.visit(node.orelse)

    def visit_Call(self, node: ast.Call) -> Any:
        if not isinstance(node.func, ast.Name):
            raise PolicyError("only direct calls to whitelisted helpers are allowed")
        name = node.func.id
        func = self.context.get(name) or HELPERS.get(name)
        if func is None or not callable(func):
            raise PolicyError(f"call to non-whitelisted function: {name!r}")
        if node.keywords:
            raise PolicyError("keyword arguments are not supported in policy expressions")
        return func(*(self.visit(a) for a in node.args))

    # Everything else is refused by design.
    def generic_visit(self, node: ast.AST) -> Any:
        raise PolicyError(f"forbidden syntax in policy expression: {type(node).__name__}")


def compile_expression(source: str) -> ast.Expression:
    """Parse and statically validate an expression."""
    if not isinstance(source, str) or not source.strip():
        raise PolicyError("empty policy expression")
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError as exc:  # pragma: no cover - surfaced to rule authors
        raise PolicyError(f"syntax error in {source!r}: {exc.msg}") from exc

    allowed = (
        ast.Expression,
        ast.Constant,
        ast.Name,
        ast.Attribute,
        ast.Subscript,
        ast.List,
        ast.Tuple,
        ast.Set,
        ast.Dict,
        ast.UnaryOp,
        ast.BoolOp,
        ast.Compare,
        ast.BinOp,
        ast.IfExp,
        ast.Call,
        ast.Load,
        ast.Not,
        ast.USub,
        ast.UAdd,
        ast.And,
        ast.Or,
    ) + tuple(_CMP_OPS) + tuple(_BIN_OPS)

    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            raise PolicyError(f"forbidden syntax: {type(node).__name__}")
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            raise PolicyError("dunder names are forbidden")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise PolicyError("dunder attribute access is forbidden")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise PolicyError("only direct helper calls are allowed")
            if node.func.id.startswith("__"):
                raise PolicyError("dunder calls are forbidden")
            if node.func.id not in ALLOWED_CALLS:
                raise PolicyError(
                    f"call to non-whitelisted function: {node.func.id!r} "
                    f"(allowed: {', '.join(sorted(ALLOWED_CALLS))})"
                )
    return tree


def evaluate(tree: ast.Expression, context: dict[str, Any]) -> Any:
    """Interpret a compiled expression against ``context``."""
    return _Interpreter(context).visit(tree)
