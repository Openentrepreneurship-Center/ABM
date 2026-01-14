"""
AI 사용 정책
보수적, 공격적, 적응적 정책 구현
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from sim.agents import DeveloperAgent
    from sim.model import ProjectModel
    from sim.tasks import Task


class AIUsagePolicy(ABC):
    """AI 사용 정책 기본 클래스"""
    
    def __init__(self, model: "ProjectModel"):
        self.model = model
    
    @abstractmethod
    def should_use_ai(self, developer: "DeveloperAgent", 
                      task: "Task") -> bool:
        """AI 사용 여부 결정"""
        pass
    
    def _sigmoid(self, x: float) -> float:
        """시그모이드 함수"""
        return 1 / (1 + np.exp(-x))


class ConservativeAIPolicy(AIUsagePolicy):
    """
    보수적 AI 정책
    - 낮은 AI 사용률
    - 높은 검증 요구
    """
    
    def should_use_ai(self, developer: "DeveloperAgent", 
                      task: "Task") -> bool:
        # 기본 사용 확률 낮춤
        base_prob = developer.attrs.ai_usage_rate * 0.5
        
        # 복잡도가 높을 때만 사용 경향
        complexity_factor = (task.complexity - 5) / 10
        if complexity_factor < 0:
            base_prob *= 0.5  # 단순 태스크에는 AI 덜 사용
        
        # 불확실성이 높으면 AI 사용 자제
        uncertainty_penalty = task.uncertainty * 0.3
        
        final_prob = max(0, min(1, base_prob - uncertainty_penalty))
        
        return self.model.rng.random() < final_prob


class AggressiveAIPolicy(AIUsagePolicy):
    """
    공격적 AI 정책
    - 높은 AI 사용률
    - 낮은 검증
    """
    
    def should_use_ai(self, developer: "DeveloperAgent", 
                      task: "Task") -> bool:
        # 기본 사용 확률 높임
        base_prob = developer.attrs.ai_usage_rate * 1.5
        base_prob = min(1.0, base_prob)
        
        # 복잡도에 관계없이 적극 사용
        complexity_bonus = task.complexity / 20
        
        # AI 숙련도가 높으면 더 적극 사용
        proficiency_bonus = developer.attrs.ai_proficiency * 0.2
        
        final_prob = min(1.0, base_prob + complexity_bonus + proficiency_bonus)
        
        return self.model.rng.random() < final_prob


class AdaptiveAIPolicy(AIUsagePolicy):
    """
    적응적 AI 정책
    - 상황에 따라 AI 사용 결정
    - 개발자 특성과 태스크 특성 모두 고려
    """
    
    def should_use_ai(self, developer: "DeveloperAgent", 
                      task: "Task") -> bool:
        # 로짓 계산
        logit = 0.0
        
        # 개발자 AI 사용 성향
        logit += 2.0 * (developer.attrs.ai_usage_rate - 0.5)
        
        # AI 숙련도
        logit += 1.5 * (developer.attrs.ai_proficiency - 0.5)
        
        # 태스크 복잡도 (복잡할수록 AI 사용 경향)
        logit += 0.3 * (task.complexity - 5)
        
        # 불확실성 (높으면 AI 사용 감소)
        logit -= 1.0 * task.uncertainty
        
        # 검증 엄격도 (높으면 AI 사용해도 괜찮음)
        logit += 0.5 * developer.attrs.verification_rigor
        
        # 위험 감수 성향
        logit += 1.0 * (developer.attrs.ai_risk_tolerance - 0.5)
        
        # 피로도 (높으면 AI 사용 증가)
        logit += 0.5 * developer.attrs.fatigue
        
        # 모듈 전문성 (낮으면 AI 사용 증가)
        expertise = developer.module_expertise.get(task.module, 0.3)
        logit -= 0.5 * expertise
        
        # 확률 계산
        prob = self._sigmoid(logit)
        
        return self.model.rng.random() < prob


def get_ai_usage_policy(policy_name: str, 
                        model: "ProjectModel") -> AIUsagePolicy:
    """정책 이름으로 정책 인스턴스 반환"""
    policies = {
        "conservative": ConservativeAIPolicy,
        "aggressive": AggressiveAIPolicy,
        "adaptive": AdaptiveAIPolicy,
    }
    
    policy_class = policies.get(policy_name)
    if policy_class is None:
        raise ValueError(f"Unknown AI usage policy: {policy_name}")
    
    return policy_class(model)

