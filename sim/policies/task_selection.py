"""
태스크 선택 정책
Pull-based 및 Manager Assign 방식 구현
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, List, Optional

import numpy as np

if TYPE_CHECKING:
    from sim.agents import DeveloperAgent
    from sim.model import ProjectModel
    from sim.tasks import Task


class TaskSelectionPolicy(ABC):
    """태스크 선택 정책 기본 클래스"""
    
    def __init__(self, model: "ProjectModel"):
        self.model = model
    
    @abstractmethod
    def select_task(self, developer: "DeveloperAgent") -> Optional["Task"]:
        """개발자에게 적합한 태스크 선택"""
        pass
    
    def get_available_tasks(self) -> List["Task"]:
        """사용 가능한 태스크 목록"""
        return self.model.backlog.get_available_tasks()


class PullBasedTaskSelection(TaskSelectionPolicy):
    """
    Pull 기반 태스크 선택
    개발자가 백로그에서 직접 태스크를 가져감
    """
    
    def select_task(self, developer: "DeveloperAgent") -> Optional["Task"]:
        available = self.get_available_tasks()
        
        if not available:
            return None
        
        # 점수 기반 태스크 선택
        scored_tasks = []
        
        for task in available:
            score = self._calculate_task_score(developer, task)
            scored_tasks.append((task, score))
        
        # 점수 순 정렬
        scored_tasks.sort(key=lambda x: x[1], reverse=True)
        
        # 상위 태스크 중 확률적 선택 (exploration 허용)
        top_k = min(3, len(scored_tasks))
        weights = [scored_tasks[i][1] for i in range(top_k)]
        
        if sum(weights) <= 0:
            return scored_tasks[0][0]
        
        probs = np.array(weights) / sum(weights)
        idx = self.model.rng.choice(top_k, p=probs)
        
        return scored_tasks[idx][0]
    
    def _calculate_task_score(self, developer: "DeveloperAgent", 
                              task: "Task") -> float:
        """태스크 적합도 점수 계산"""
        score = 1.0
        
        # 1. 모듈 연속성 (컨텍스트 스위칭 최소화)
        if developer.previous_module is not None:
            if task.module == developer.previous_module:
                score *= 1.5  # 같은 모듈 선호
        
        # 2. 모듈 전문성
        expertise = developer.module_expertise.get(task.module, 0.3)
        score *= (0.5 + expertise)
        
        # 3. 복잡도 적합성 (스킬에 맞는 복잡도)
        skill_match = 1 - abs(
            developer.attrs.skill_domain - (task.complexity / 10)
        )
        score *= skill_match
        
        # 4. 의존성 우선순위 (의존하는 태스크가 많을수록 우선)
        dependents_count = len(task.dependents)
        score *= (1 + dependents_count * 0.1)
        
        return max(0.1, score)


class ManagerAssignTaskSelection(TaskSelectionPolicy):
    """
    매니저 할당 방식
    팀 리드가 태스크를 분배
    """
    
    def select_task(self, developer: "DeveloperAgent") -> Optional["Task"]:
        available = self.get_available_tasks()
        
        if not available:
            return None
        
        # 팀 리드인 경우: 팀원에게 할당할 태스크 선택
        # 일반 개발자인 경우: 할당된 태스크가 있으면 수행
        
        team = self.model.network.get_team(developer.developer_id)
        
        # 같은 모듈의 태스크 우선
        module_tasks = [t for t in available if t.module % 5 == (team or 0)]
        
        if module_tasks:
            # 복잡도와 스킬 매칭
            best_match = min(
                module_tasks,
                key=lambda t: abs(t.complexity / 10 - developer.attrs.skill_domain)
            )
            return best_match
        
        # 없으면 아무거나
        if available:
            return self.model.rng.choice(available)
        
        return None


def get_task_selection_policy(policy_name: str, 
                               model: "ProjectModel") -> TaskSelectionPolicy:
    """정책 이름으로 정책 인스턴스 반환"""
    policies = {
        "pull_based": PullBasedTaskSelection,
        "manager_assign": ManagerAssignTaskSelection,
    }
    
    policy_class = policies.get(policy_name)
    if policy_class is None:
        raise ValueError(f"Unknown task selection policy: {policy_name}")
    
    return policy_class(model)

