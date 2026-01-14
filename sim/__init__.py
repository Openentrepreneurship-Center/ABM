"""
Mesa 기반 개발자-AI 상호작용 ABM 시뮬레이션
Developer-AI Interaction Agent-Based Model Simulation
"""

__version__ = "1.0.0"
__author__ = "ABM Development Team"

from sim.model import ProjectModel
from sim.agents import DeveloperAgent
from sim.tasks import Task, Backlog, DependencyGraph

__all__ = [
    "ProjectModel",
    "DeveloperAgent", 
    "Task",
    "Backlog",
    "DependencyGraph",
]

