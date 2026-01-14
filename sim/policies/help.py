"""
도움 요청/제공 정책
네트워크 기반, 랜덤, 스킬 기반 정책 구현
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Optional

import numpy as np

if TYPE_CHECKING:
    from sim.agents import DeveloperAgent
    from sim.model import ProjectModel
    from sim.tasks import Task


class HelpPolicy(ABC):
    """도움 정책 기본 클래스"""
    
    def __init__(self, model: "ProjectModel"):
        self.model = model
    
    @abstractmethod
    def find_helper(self, requester: "DeveloperAgent", 
                    task: "Task") -> Optional[int]:
        """도움 제공자 찾기"""
        pass
    
    def get_available_helpers(self, requester: "DeveloperAgent") -> list:
        """사용 가능한 도움 제공자 목록"""
        helpers = []
        for dev in self.model.developers:
            if dev.developer_id == requester.developer_id:
                continue
            # IDLE 또는 WORKING 상태인 개발자만
            from sim.agents import DeveloperState
            if dev.state in [DeveloperState.IDLE, DeveloperState.WORKING]:
                helpers.append(dev)
        return helpers


class NetworkBasedHelpPolicy(HelpPolicy):
    """
    네트워크 기반 도움 정책
    - 네트워크 이웃 중에서 선택
    - 신뢰도와 스킬 고려
    """
    
    def find_helper(self, requester: "DeveloperAgent", 
                    task: "Task") -> Optional[int]:
        neighbors = self.model.network.get_neighbors(requester.developer_id)
        
        if not neighbors:
            return None
        
        available_helpers = self.get_available_helpers(requester)
        available_ids = {h.developer_id for h in available_helpers}
        
        # 이웃 중 사용 가능한 개발자
        neighbor_helpers = [n for n in neighbors if n in available_ids]
        
        if not neighbor_helpers:
            return None
        
        # 점수 계산
        scores = []
        for helper_id in neighbor_helpers:
            helper = self.model.get_developer(helper_id)
            if not helper:
                continue
            
            trust = self.model.network.get_trust(
                requester.developer_id, helper_id
            )
            skill = helper.attrs.skill_domain
            help_tendency = helper.attrs.help_giving
            expertise = helper.module_expertise.get(task.module, 0.3)
            
            score = (
                trust * 0.3 +
                skill * 0.25 +
                help_tendency * 0.25 +
                expertise * 0.2
            )
            scores.append((helper_id, score))
        
        if not scores:
            return None
        
        # 점수에 비례한 확률적 선택
        scores.sort(key=lambda x: x[1], reverse=True)
        weights = np.array([s[1] for s in scores])
        
        if weights.sum() <= 0:
            return scores[0][0]
        
        probs = weights / weights.sum()
        idx = self.model.rng.choice(len(scores), p=probs)
        
        return scores[idx][0]


class RandomHelpPolicy(HelpPolicy):
    """
    랜덤 도움 정책
    - 무작위로 도움 제공자 선택
    """
    
    def find_helper(self, requester: "DeveloperAgent", 
                    task: "Task") -> Optional[int]:
        available = self.get_available_helpers(requester)
        
        if not available:
            return None
        
        helper = self.model.rng.choice(available)
        return helper.developer_id


class SkillBasedHelpPolicy(HelpPolicy):
    """
    스킬 기반 도움 정책
    - 해당 태스크에 가장 적합한 스킬을 가진 개발자 선택
    - 네트워크 구조 무시
    """
    
    def find_helper(self, requester: "DeveloperAgent", 
                    task: "Task") -> Optional[int]:
        available = self.get_available_helpers(requester)
        
        if not available:
            return None
        
        # 스킬 점수 계산
        scores = []
        for helper in available:
            skill_score = helper.attrs.skill_domain
            expertise = helper.module_expertise.get(task.module, 0.3)
            
            # 불확실성 대응 능력
            uncertainty_handling = (
                helper.attrs.skill_domain * 0.4 +
                helper.attrs.experience_years / 10 * 0.3 +
                expertise * 0.3
            )
            
            score = skill_score * 0.4 + expertise * 0.4 + uncertainty_handling * 0.2
            scores.append((helper.developer_id, score))
        
        if not scores:
            return None
        
        # 상위 3명 중 랜덤 선택
        scores.sort(key=lambda x: x[1], reverse=True)
        top_k = min(3, len(scores))
        idx = self.model.rng.integers(0, top_k)
        
        return scores[idx][0]


def get_help_policy(policy_name: str, 
                    model: "ProjectModel") -> HelpPolicy:
    """정책 이름으로 정책 인스턴스 반환"""
    policies = {
        "network_based": NetworkBasedHelpPolicy,
        "random": RandomHelpPolicy,
        "skill_based": SkillBasedHelpPolicy,
    }
    
    policy_class = policies.get(policy_name)
    if policy_class is None:
        raise ValueError(f"Unknown help policy: {policy_name}")
    
    return policy_class(model)

