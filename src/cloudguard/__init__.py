"""CloudGuard - context-aware cloud misconfiguration detection and risk-gated
automated remediation.

Research prototype accompanying a final-year thesis on the *safety* of automated
cloud remediation.  Public surface:

    from cloudguard import Engine, RiskModel, Remediator, scenario
"""

from .engine import Engine, Finding, Rule, RuleError
from .model import CloudGraph, Resource
from .policy import PolicyError
from .remediation import (
    AUTO,
    APPROVE,
    MANUAL,
    Action,
    Executor,
    Plan,
    Remediator,
    RemediationReport,
    RiskModel,
    plan_from_finding,
)
from .scenario import Scenario, ScenarioError, load_all

__version__ = "0.1.0"

__all__ = [
    "Engine",
    "Finding",
    "Rule",
    "RuleError",
    "CloudGraph",
    "Resource",
    "PolicyError",
    "Action",
    "Plan",
    "RiskModel",
    "Executor",
    "Remediator",
    "RemediationReport",
    "plan_from_finding",
    "AUTO",
    "APPROVE",
    "MANUAL",
    "Scenario",
    "ScenarioError",
    "load_all",
    "__version__",
]
