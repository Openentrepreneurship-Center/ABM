"""
통합/머지 정책
충돌 발생 및 해결 처리
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Dict, List

import numpy as np

if TYPE_CHECKING:
    from sim.agents import DeveloperAgent
    from sim.model import ProjectModel
    from sim.tasks import Task, TaskState


class IntegrationPolicy(ABC):
    """통합 정책 기본 클래스"""
    
    def __init__(self, model: "ProjectModel"):
        self.model = model
    
    @abstractmethod
    def process_integration(self, developer: "DeveloperAgent") -> None:
        """통합 처리"""
        pass
    
    @abstractmethod
    def check_conflict(self, task: "Task") -> bool:
        """충돌 발생 여부 확인"""
        pass


class StandardIntegrationPolicy(IntegrationPolicy):
    """
    표준 통합 정책
    - 동일 모듈 병렬 작업 시 충돌 확률
    - 커뮤니케이션 효율에 따른 해결 비용
    """
    
    def process_integration(self, developer: "DeveloperAgent") -> None:
        from sim.agents import DeveloperState
        from sim.tasks import TaskState
        
        # MERGED 상태의 모든 태스크 처리 (첫 번째 개발자가 처리)
        if developer.developer_id != 0:
            return  # 첫 번째 개발자만 통합 처리
        
        merged_tasks = [
            t for t in self.model.backlog.tasks.values()
            if t.state == TaskState.MERGED
        ]
        
        for task in merged_tasks:
            # 충돌 체크
            assigned_dev = self.model.get_developer(task.assigned_to) if task.assigned_to else developer
            if self.check_conflict(task):
                self._handle_conflict(assigned_dev or developer, task)
            else:
                # 배포
                task.deploy(self.model.schedule.steps)
                self.model.backlog.mark_deployed(task.task_id)
    
    def check_conflict(self, task: "Task") -> bool:
        from sim.tasks import TaskState
        
        # 동일 모듈에서 동시에 작업 중인 태스크 수
        concurrent_tasks = self.model.backlog.get_in_progress_by_module(task.module)
        
        if len(concurrent_tasks) <= 1:
            return False
        
        # 충돌 확률 계산
        base_prob = self.model.config.collaboration.conflict_base_prob
        concurrency_factor = len(concurrent_tasks) / 5  # 동시 작업 수에 비례
        
        conflict_prob = min(0.8, base_prob * (1 + concurrency_factor))
        
        return self.model.rng.random() < conflict_prob
    
    def _handle_conflict(self, developer: "DeveloperAgent", 
                         task: "Task") -> None:
        from sim.agents import DeveloperState
        
        # 충돌 발생
        task.conflict_occurred = True
        
        # 해결 비용 계산
        base_cost = self.model.config.collaboration.conflict_resolution_cost_mean
        std = self.model.config.collaboration.conflict_resolution_cost_std
        
        cost = self.model.rng.normal(base_cost, std)
        
        # 커뮤니케이션 효율에 따른 비용 감소
        efficiency_factor = 1 - developer.attrs.comm_efficiency * 0.3
        cost *= efficiency_factor
        
        task.conflict_resolution_cost = max(0.5, cost)
        
        # 개발자 상태 변경
        developer.state = DeveloperState.RESOLVING_CONFLICT
        developer.conflict_resolution_remaining = task.conflict_resolution_cost


class StrictIntegrationPolicy(IntegrationPolicy):
    """
    엄격한 통합 정책
    - 높은 충돌 감지율
    - 추가 검증 단계
    """
    
    def process_integration(self, developer: "DeveloperAgent") -> None:
        from sim.agents import DeveloperState
        from sim.tasks import TaskState
        
        # 첫 번째 개발자만 통합 처리
        if developer.developer_id != 0:
            return
        
        merged_tasks = [
            t for t in self.model.backlog.tasks.values()
            if t.state == TaskState.MERGED
        ]
        
        for task in merged_tasks:
            assigned_dev = self.model.get_developer(task.assigned_to) if task.assigned_to else developer
            
            # 추가 검증
            if not self._additional_validation(task):
                # 리워크 필요
                task.state = TaskState.REWORK
                task.remaining_work += task.initial_work * 0.2
                if assigned_dev:
                    assigned_dev.current_task_id = task.task_id
                    assigned_dev.state = DeveloperState.WORKING
                continue
            
            if self.check_conflict(task):
                self._handle_conflict(assigned_dev or developer, task)
            else:
                task.deploy(self.model.schedule.steps)
                self.model.backlog.mark_deployed(task.task_id)
    
    def _additional_validation(self, task: "Task") -> bool:
        """추가 검증"""
        # AI 많이 사용한 태스크는 추가 검증 필요
        if task.ai_usage_intensity > 0.7:
            return self.model.rng.random() > 0.2  # 20% 확률로 실패
        return True
    
    def check_conflict(self, task: "Task") -> bool:
        from sim.tasks import TaskState
        
        concurrent_tasks = self.model.backlog.get_in_progress_by_module(task.module)
        
        if len(concurrent_tasks) <= 1:
            return False
        
        # 더 높은 기본 충돌 확률
        base_prob = self.model.config.collaboration.conflict_base_prob * 1.5
        concurrency_factor = len(concurrent_tasks) / 4
        
        conflict_prob = min(0.9, base_prob * (1 + concurrency_factor))
        
        return self.model.rng.random() < conflict_prob
    
    def _handle_conflict(self, developer: "DeveloperAgent", 
                         task: "Task") -> None:
        from sim.agents import DeveloperState
        
        task.conflict_occurred = True
        
        # 더 높은 해결 비용
        base_cost = self.model.config.collaboration.conflict_resolution_cost_mean * 1.3
        std = self.model.config.collaboration.conflict_resolution_cost_std
        
        cost = self.model.rng.normal(base_cost, std)
        efficiency_factor = 1 - developer.attrs.comm_efficiency * 0.25
        
        task.conflict_resolution_cost = max(1.0, cost * efficiency_factor)
        
        developer.state = DeveloperState.RESOLVING_CONFLICT
        developer.conflict_resolution_remaining = task.conflict_resolution_cost


def get_integration_policy(policy_name: str, 
                           model: "ProjectModel") -> IntegrationPolicy:
    """정책 이름으로 정책 인스턴스 반환"""
    policies = {
        "standard": StandardIntegrationPolicy,
        "strict": StrictIntegrationPolicy,
    }
    
    policy_class = policies.get(policy_name)
    if policy_class is None:
        raise ValueError(f"Unknown integration policy: {policy_name}")
    
    return policy_class(model)

