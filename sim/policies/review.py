"""
코드 리뷰 정책
표준, 엄격, 관대한 리뷰 정책 구현
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from sim.agents import DeveloperAgent
    from sim.model import ProjectModel
    from sim.tasks import Task


class ReviewPolicy(ABC):
    """리뷰 정책 기본 클래스"""
    
    def __init__(self, model: "ProjectModel"):
        self.model = model
    
    @abstractmethod
    def perform_review(self, reviewer: "DeveloperAgent", 
                       task: "Task") -> bool:
        """리뷰 수행, 승인 시 True"""
        pass
    
    @abstractmethod
    def get_review_duration(self, reviewer: "DeveloperAgent",
                            task: "Task") -> float:
        """리뷰 소요 시간 계산"""
        pass


class StandardReviewPolicy(ReviewPolicy):
    """
    표준 리뷰 정책
    - 기본적인 품질 검사
    - 적당한 리뷰 시간
    """
    
    def perform_review(self, reviewer: "DeveloperAgent", 
                       task: "Task") -> bool:
        # 기본 승인 확률
        base_approval = 0.7
        
        # 리뷰어 엄격도
        strictness_effect = (0.5 - reviewer.attrs.review_strictness) * 0.3
        
        # 태스크 복잡도
        complexity_effect = (5 - task.complexity) / 20
        
        # AI 사용 여부 (검증 여부에 따라 다름)
        ai_effect = 0.0
        if task.ai_used:
            if task.ai_usage_intensity > 0.5:
                ai_effect = -0.1  # 과도한 AI 사용은 더 신중히
        
        approval_prob = base_approval + strictness_effect + complexity_effect + ai_effect
        approval_prob = max(0.3, min(0.95, approval_prob))
        
        return self.model.rng.random() < approval_prob
    
    def get_review_duration(self, reviewer: "DeveloperAgent",
                            task: "Task") -> float:
        base_time = self.model.config.collaboration.review_time_mean
        std = self.model.config.collaboration.review_time_std
        
        # 복잡도에 따른 조정
        complexity_factor = 1 + (task.complexity - 5) * 0.1
        
        # 리뷰어 효율
        efficiency_factor = 1 / (0.5 + reviewer.attrs.comm_efficiency * 0.5)
        
        duration = self.model.rng.normal(base_time, std)
        duration *= complexity_factor * efficiency_factor
        
        return max(0.5, duration)


class StrictReviewPolicy(ReviewPolicy):
    """
    엄격한 리뷰 정책
    - 높은 품질 요구
    - 긴 리뷰 시간
    - 결함 탐지율 높음
    """
    
    def perform_review(self, reviewer: "DeveloperAgent", 
                       task: "Task") -> bool:
        # 기본 승인 확률 낮음
        base_approval = 0.5
        
        # 리뷰어의 테스트 스킬이 높으면 더 엄격
        skill_effect = -0.1 * reviewer.attrs.skill_testing
        
        # 복잡도가 높으면 더 까다로움
        complexity_effect = (5 - task.complexity) / 15
        
        # AI 사용 시 추가 검토
        ai_effect = -0.15 if task.ai_used else 0.0
        
        approval_prob = base_approval + skill_effect + complexity_effect + ai_effect
        approval_prob = max(0.2, min(0.8, approval_prob))
        
        return self.model.rng.random() < approval_prob
    
    def get_review_duration(self, reviewer: "DeveloperAgent",
                            task: "Task") -> float:
        base_time = self.model.config.collaboration.review_time_mean * 1.5
        std = self.model.config.collaboration.review_time_std
        
        complexity_factor = 1 + (task.complexity - 5) * 0.15
        
        duration = self.model.rng.normal(base_time, std)
        duration *= complexity_factor
        
        return max(1.0, duration)


class LenientReviewPolicy(ReviewPolicy):
    """
    관대한 리뷰 정책
    - 빠른 승인
    - 짧은 리뷰 시간
    - 결함 탐지율 낮음
    """
    
    def perform_review(self, reviewer: "DeveloperAgent", 
                       task: "Task") -> bool:
        # 기본 승인 확률 높음
        base_approval = 0.85
        
        # 복잡도 영향 적음
        complexity_effect = (5 - task.complexity) / 30
        
        approval_prob = base_approval + complexity_effect
        approval_prob = max(0.6, min(0.98, approval_prob))
        
        return self.model.rng.random() < approval_prob
    
    def get_review_duration(self, reviewer: "DeveloperAgent",
                            task: "Task") -> float:
        base_time = self.model.config.collaboration.review_time_mean * 0.7
        std = self.model.config.collaboration.review_time_std * 0.5
        
        duration = self.model.rng.normal(base_time, std)
        
        return max(0.3, duration)


def get_review_policy(policy_name: str, 
                      model: "ProjectModel") -> ReviewPolicy:
    """정책 이름으로 정책 인스턴스 반환"""
    policies = {
        "standard": StandardReviewPolicy,
        "strict": StrictReviewPolicy,
        "lenient": LenientReviewPolicy,
    }
    
    policy_class = policies.get(policy_name)
    if policy_class is None:
        raise ValueError(f"Unknown review policy: {policy_name}")
    
    return policy_class(model)

