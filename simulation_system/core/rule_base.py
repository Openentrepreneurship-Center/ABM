"""
확장 가능한 Rule 시스템
다양한 규칙을 정의하고 적용할 수 있는 플러그인 구조
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Any, Type, Optional, Callable
from enum import Enum, auto
import random


class RuleCategory(Enum):
    """규칙 카테고리"""
    MOVEMENT = "movement"
    INTERACTION = "interaction"
    TASK = "task"
    AI_USAGE = "ai_usage"
    COLLABORATION = "collaboration"
    QUALITY = "quality"
    LEARNING = "learning"
    SCHEDULING = "scheduling"


@dataclass
class RuleConfig:
    """규칙 설정"""
    enabled: bool = True
    priority: int = 0
    probability: float = 1.0
    parameters: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}


class RuleBase(ABC):
    """규칙 베이스 클래스"""
    
    name: str = "base_rule"
    category: RuleCategory = RuleCategory.TASK
    description: str = ""
    
    def __init__(self, config: RuleConfig = None):
        self.config = config or RuleConfig()
    
    @abstractmethod
    def evaluate(self, agent: 'AgentBase', environment: 'Environment') -> bool:
        """규칙 조건 평가"""
        pass
    
    @abstractmethod
    def apply(self, agent: 'AgentBase', environment: 'Environment') -> Any:
        """규칙 적용"""
        pass
    
    def should_apply(self) -> bool:
        """확률적으로 적용 여부 결정"""
        return self.config.enabled and random.random() < self.config.probability
    
    def to_dict(self) -> Dict:
        return {
            'name': self.name,
            'category': self.category.value,
            'description': self.description,
            'enabled': self.config.enabled,
            'priority': self.config.priority,
            'parameters': self.config.parameters,
        }


class RuleRegistry:
    """규칙 레지스트리"""
    
    _rules: Dict[str, Type[RuleBase]] = {}
    _instances: Dict[str, RuleBase] = {}
    
    @classmethod
    def register(cls, rule_class: Type[RuleBase]) -> Type[RuleBase]:
        """규칙 등록"""
        cls._rules[rule_class.name] = rule_class
        return rule_class
    
    @classmethod
    def create(cls, rule_name: str, config: RuleConfig = None) -> RuleBase:
        """규칙 인스턴스 생성"""
        if rule_name not in cls._rules:
            raise ValueError(f"Unknown rule: {rule_name}")
        
        instance = cls._rules[rule_name](config)
        cls._instances[rule_name] = instance
        return instance
    
    @classmethod
    def get_all_rules(cls) -> Dict[str, Type[RuleBase]]:
        """모든 등록된 규칙 반환"""
        return cls._rules.copy()
    
    @classmethod
    def get_rules_by_category(cls, category: RuleCategory) -> List[Type[RuleBase]]:
        """카테고리별 규칙 반환"""
        return [r for r in cls._rules.values() if r.category == category]
    
    @classmethod
    def get_active_rules(cls) -> List[RuleBase]:
        """활성화된 규칙 인스턴스 반환"""
        return [r for r in cls._instances.values() if r.config.enabled]


# ============ 구체적인 규칙들 ============

@RuleRegistry.register
class FatigueRecoveryRule(RuleBase):
    """피로도 회복 규칙"""
    name = "fatigue_recovery"
    category = RuleCategory.SCHEDULING
    description = "에이전트가 휴식 중일 때 피로도 회복"
    
    def evaluate(self, agent, environment) -> bool:
        from .agent_base import AgentState
        return agent.state == AgentState.RESTING
    
    def apply(self, agent, environment):
        recovery_rate = self.config.parameters.get('recovery_rate', 0.02)
        agent.attributes.fatigue = max(0, agent.attributes.fatigue - recovery_rate)


@RuleRegistry.register
class ForcedRestRule(RuleBase):
    """강제 휴식 규칙"""
    name = "forced_rest"
    category = RuleCategory.SCHEDULING
    description = "피로도가 임계치를 넘으면 강제 휴식"
    
    def evaluate(self, agent, environment) -> bool:
        threshold = self.config.parameters.get('threshold', 0.9)
        return agent.attributes.fatigue >= threshold
    
    def apply(self, agent, environment):
        from .agent_base import AgentState
        agent.state = AgentState.RESTING
        return "forced_rest"


@RuleRegistry.register
class AIUsageRule(RuleBase):
    """AI 사용 규칙"""
    name = "ai_usage"
    category = RuleCategory.AI_USAGE
    description = "조건에 따라 AI 도구 사용"
    
    def evaluate(self, agent, environment) -> bool:
        from .agent_base import AgentState
        if agent.state != AgentState.WORKING:
            return False
        
        # AI 숙련도에 따른 사용 확률
        base_prob = agent.attributes.ai_proficiency
        task_complexity = self.config.parameters.get('task_complexity', 0.5)
        
        # 복잡한 태스크일수록 AI 사용 확률 증가
        use_prob = base_prob * (0.5 + task_complexity * 0.5)
        return random.random() < use_prob
    
    def apply(self, agent, environment):
        speed_gain = self.config.parameters.get('speed_gain', 0.3)
        bug_risk = self.config.parameters.get('bug_risk', 0.1)
        
        agent.stats['ai_usage'] += 1
        agent.attributes.work_speed *= (1 + speed_gain)
        
        # 버그 발생 확률
        if random.random() < bug_risk * (1 - agent.attributes.ai_proficiency):
            agent.stats['bugs_introduced'] += 1
            return "ai_bug"
        
        return "ai_success"


@RuleRegistry.register
class ConservativeAIRule(RuleBase):
    """보수적 AI 사용 규칙"""
    name = "conservative_ai"
    category = RuleCategory.AI_USAGE
    description = "AI 사용을 최소화하고 검증 강화"
    
    def evaluate(self, agent, environment) -> bool:
        from .agent_base import AgentState
        return agent.state == AgentState.WORKING and agent.attributes.ai_proficiency > 0.7
    
    def apply(self, agent, environment):
        # 낮은 속도 향상, 낮은 버그 리스크
        if random.random() < 0.3:  # 30% 확률로만 AI 사용
            agent.stats['ai_usage'] += 1
            return "conservative_ai_used"
        return "ai_skipped"


@RuleRegistry.register  
class AggressiveAIRule(RuleBase):
    """적극적 AI 사용 규칙"""
    name = "aggressive_ai"
    category = RuleCategory.AI_USAGE
    description = "AI를 최대한 활용하여 속도 극대화"
    
    def evaluate(self, agent, environment) -> bool:
        from .agent_base import AgentState
        return agent.state == AgentState.WORKING
    
    def apply(self, agent, environment):
        # 높은 속도 향상, 높은 버그 리스크
        agent.stats['ai_usage'] += 1
        speed_gain = 0.5
        bug_risk = 0.2
        
        agent.task_progress += speed_gain
        
        if random.random() < bug_risk:
            agent.stats['bugs_introduced'] += 1
            return "ai_bug"
        return "aggressive_ai_success"


@RuleRegistry.register
class HelpRequestRule(RuleBase):
    """도움 요청 규칙"""
    name = "help_request"
    category = RuleCategory.COLLABORATION
    description = "어려운 상황에서 도움 요청"
    
    def evaluate(self, agent, environment) -> bool:
        from .agent_base import AgentState
        if agent.state != AgentState.WORKING:
            return False
        
        # 스킬이 낮거나 막혔을 때
        stuck_threshold = self.config.parameters.get('stuck_threshold', 0.3)
        return agent.get_effective_skill() < stuck_threshold
    
    def apply(self, agent, environment):
        # 도움을 줄 수 있는 시니어 찾기
        from .agent_base import AgentType, AgentState
        
        helpers = [a for a in environment.agents 
                   if a.id != agent.id 
                   and a.agent_type in [AgentType.SENIOR_DEVELOPER, AgentType.TEAM_LEAD]
                   and a.state == AgentState.IDLE]
        
        if helpers:
            helper = random.choice(helpers)
            agent.interact_with(helper, "help_request")
            agent.stats['help_received'] += 1
            return f"help_from_{helper.id}"
        
        return "no_helper_available"


@RuleRegistry.register
class KnowledgeTransferRule(RuleBase):
    """지식 전파 규칙"""
    name = "knowledge_transfer"
    category = RuleCategory.LEARNING
    description = "상호작용 시 지식 전파"
    
    def evaluate(self, agent, environment) -> bool:
        from .agent_base import AgentState
        return agent.state == AgentState.HELPING
    
    def apply(self, agent, environment):
        transfer_rate = self.config.parameters.get('transfer_rate', 0.05)
        
        # 도움받는 에이전트의 스킬 향상
        for interaction in agent.interaction_queue:
            if interaction['type'] == 'help_request':
                partner_id = interaction['partner']
                partner = environment.get_agent(partner_id)
                if partner:
                    skill_gain = transfer_rate * agent.attributes.skill_level
                    partner.attributes.skill_level = min(1.0, 
                        partner.attributes.skill_level + skill_gain)
                    return f"knowledge_to_{partner_id}"
        
        return "no_transfer"


@RuleRegistry.register
class QualityCheckRule(RuleBase):
    """품질 검사 규칙"""
    name = "quality_check"
    category = RuleCategory.QUALITY
    description = "작업 완료 시 품질 검사"
    
    def evaluate(self, agent, environment) -> bool:
        return agent.task_progress >= 1.0
    
    def apply(self, agent, environment):
        quality_threshold = self.config.parameters.get('threshold', 0.7)
        
        # 품질 점수 계산
        quality = agent.attributes.quality_focus * agent.get_effective_skill()
        
        # AI 사용 시 품질 변동
        if agent.stats['ai_usage'] > 0:
            ai_quality_factor = self.config.parameters.get('ai_quality_factor', 0.9)
            quality *= ai_quality_factor
        
        if quality >= quality_threshold:
            agent.stats['tasks_completed'] += 1
            agent.current_task = None
            agent.task_progress = 0
            return "quality_passed"
        else:
            agent.task_progress = 0.5  # 재작업 필요
            return "quality_failed"


@RuleRegistry.register
class CollaborationBoostRule(RuleBase):
    """협업 부스트 규칙"""
    name = "collaboration_boost"
    category = RuleCategory.COLLABORATION
    description = "근처 에이전트와 협업 시 생산성 향상"
    
    def evaluate(self, agent, environment) -> bool:
        from .agent_base import AgentState
        return agent.state == AgentState.WORKING
    
    def apply(self, agent, environment):
        boost_radius = self.config.parameters.get('radius', 100)
        boost_factor = self.config.parameters.get('boost_factor', 0.1)
        
        # 근처 작업 중인 에이전트 수 계산
        from .agent_base import AgentState
        nearby = 0
        for other in environment.agents:
            if other.id == agent.id:
                continue
            dx = other.visual.x - agent.visual.x
            dy = other.visual.y - agent.visual.y
            dist = (dx*dx + dy*dy) ** 0.5
            if dist < boost_radius and other.state == AgentState.WORKING:
                nearby += 1
        
        # 협업 부스트 적용
        if nearby > 0:
            boost = boost_factor * min(nearby, 3) * agent.attributes.collaboration
            agent.task_progress += boost
            return f"collab_boost_{nearby}"
        
        return "no_boost"


@RuleRegistry.register
class RandomMovementRule(RuleBase):
    """랜덤 이동 규칙"""
    name = "random_movement"
    category = RuleCategory.MOVEMENT
    description = "IDLE 상태에서 랜덤 이동"
    
    def evaluate(self, agent, environment) -> bool:
        from .agent_base import AgentState
        return agent.state == AgentState.IDLE and random.random() < 0.05
    
    def apply(self, agent, environment):
        # 환경 경계 내에서 랜덤 위치로 이동
        bounds = environment.config.bounds
        new_x = random.uniform(bounds[0], bounds[2])
        new_y = random.uniform(bounds[1], bounds[3])
        agent.move_to(new_x, new_y)
        return "random_move"


@RuleRegistry.register
class ReturnToDeskRule(RuleBase):
    """책상 복귀 규칙"""
    name = "return_to_desk"
    category = RuleCategory.MOVEMENT
    description = "작업 시작 시 책상으로 복귀"
    
    def evaluate(self, agent, environment) -> bool:
        from .agent_base import AgentState
        return agent.state == AgentState.WORKING
    
    def apply(self, agent, environment):
        # 할당된 책상 위치로 이동
        if hasattr(agent, 'desk_position'):
            agent.move_to(agent.desk_position[0], agent.desk_position[1])
            return "return_to_desk"
        return "no_desk"


@RuleRegistry.register
class MoraleEffectRule(RuleBase):
    """사기 영향 규칙"""
    name = "morale_effect"
    category = RuleCategory.SCHEDULING
    description = "사기에 따른 생산성 변화"
    
    def evaluate(self, agent, environment) -> bool:
        return True
    
    def apply(self, agent, environment):
        morale = agent.attributes.morale
        
        # 사기에 따른 작업 속도 조정
        if morale > 0.8:
            agent.attributes.work_speed = 1.2
        elif morale < 0.3:
            agent.attributes.work_speed = 0.7
        else:
            agent.attributes.work_speed = 1.0
        
        # 사기 자연 감소
        agent.attributes.morale = max(0.1, agent.attributes.morale - 0.001)
        
        return f"morale_{morale:.2f}"


@RuleRegistry.register
class TaskPriorityRule(RuleBase):
    """태스크 우선순위 규칙"""
    name = "task_priority"
    category = RuleCategory.TASK
    description = "우선순위에 따른 태스크 선택"
    
    def evaluate(self, agent, environment) -> bool:
        from .agent_base import AgentState
        return agent.state == AgentState.IDLE and not agent.current_task
    
    def apply(self, agent, environment):
        # 환경에서 사용 가능한 태스크 가져오기
        available_tasks = environment.get_available_tasks()
        
        if not available_tasks:
            return "no_tasks"
        
        # 우선순위 정렬
        strategy = self.config.parameters.get('strategy', 'priority')
        
        if strategy == 'priority':
            tasks = sorted(available_tasks, key=lambda t: t.get('priority', 0), reverse=True)
        elif strategy == 'complexity':
            # 스킬에 맞는 복잡도 선택
            tasks = sorted(available_tasks, 
                          key=lambda t: abs(t.get('complexity', 0.5) - agent.attributes.skill_level))
        else:
            tasks = available_tasks
        
        agent.current_task = tasks[0]
        return f"assigned_{tasks[0].get('id', 'unknown')}"

