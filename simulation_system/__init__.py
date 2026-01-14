"""
Modular ABM Simulation System
확장 가능한 Agent-Based Modeling 시뮬레이션 시스템
"""

from .core.agent_base import AgentBase, AgentType, AgentState
from .core.rule_base import RuleBase, RuleRegistry
from .core.environment import Environment, EnvironmentConfig
from .core.simulation import Simulation

__version__ = "1.0.0"
__all__ = [
    "AgentBase", "AgentType", "AgentState",
    "RuleBase", "RuleRegistry", 
    "Environment", "EnvironmentConfig",
    "Simulation"
]

