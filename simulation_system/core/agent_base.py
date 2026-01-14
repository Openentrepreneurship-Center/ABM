"""
확장 가능한 Agent 시스템
다양한 타입의 Agent를 정의하고 등록할 수 있는 플러그인 구조
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Type, Callable
import random
import math


class AgentState(Enum):
    """에이전트 상태"""
    IDLE = auto()
    WORKING = auto()
    MOVING = auto()
    INTERACTING = auto()
    WAITING = auto()
    HELPING = auto()
    BLOCKED = auto()
    RESTING = auto()


class AgentType(Enum):
    """에이전트 타입"""
    DEVELOPER = "developer"
    SENIOR_DEVELOPER = "senior_developer"
    JUNIOR_DEVELOPER = "junior_developer"
    TEAM_LEAD = "team_lead"
    QA_ENGINEER = "qa_engineer"
    DEVOPS = "devops"
    MANAGER = "manager"
    INTERN = "intern"


@dataclass
class AgentAttributes:
    """에이전트 속성"""
    # 기본 능력치
    skill_level: float = 0.5          # 0-1 스킬 레벨
    experience: float = 0.5           # 0-1 경험치
    learning_rate: float = 0.1        # 학습 속도
    
    # AI 관련
    ai_proficiency: float = 0.5       # AI 도구 숙련도
    ai_trust: float = 0.5             # AI 신뢰도
    
    # 협업 관련
    communication: float = 0.5        # 의사소통 능력
    helpfulness: float = 0.5          # 도움 성향
    collaboration: float = 0.5        # 협업 능력
    
    # 작업 특성
    work_speed: float = 1.0           # 작업 속도
    quality_focus: float = 0.5        # 품질 중시도
    multitasking: float = 0.3         # 멀티태스킹 능력
    
    # 상태 변수
    fatigue: float = 0.0              # 피로도 0-1
    morale: float = 0.8               # 사기 0-1
    focus: float = 0.8                # 집중도 0-1


@dataclass
class VisualProperties:
    """시각화 속성"""
    color: tuple = (100, 149, 237)    # RGB 색상
    size: float = 1.0                  # 크기 배율
    icon: str = "👤"                  # 아이콘
    label: str = ""                    # 라벨
    animation_speed: float = 1.0       # 애니메이션 속도
    
    # 위치
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0                     # 높이 (이소메트릭)
    target_x: float = 0.0
    target_y: float = 0.0
    
    # 애니메이션 상태
    animation_frame: int = 0
    facing: str = "front"              # front, back, left, right


class AgentBase(ABC):
    """에이전트 베이스 클래스"""
    
    # 클래스 레지스트리
    _registry: Dict[str, Type['AgentBase']] = {}
    
    def __init__(self, 
                 agent_id: int,
                 agent_type: AgentType,
                 environment: 'Environment' = None,
                 attributes: AgentAttributes = None,
                 visual: VisualProperties = None):
        self.id = agent_id
        self.agent_type = agent_type
        self.environment = environment
        self.attributes = attributes or AgentAttributes()
        self.visual = visual or VisualProperties()
        self.state = AgentState.IDLE
        
        # 통계
        self.stats = {
            'tasks_completed': 0,
            'ai_usage': 0,
            'help_given': 0,
            'help_received': 0,
            'interactions': 0,
            'bugs_introduced': 0,
            'bugs_fixed': 0,
        }
        
        # 현재 작업
        self.current_task = None
        self.task_progress = 0.0
        
        # 상호작용 큐
        self.interaction_queue: List[Dict] = []
        
    @classmethod
    def register(cls, agent_type: str):
        """에이전트 타입 등록 데코레이터"""
        def decorator(agent_class: Type['AgentBase']):
            cls._registry[agent_type] = agent_class
            return agent_class
        return decorator
    
    @classmethod
    def create(cls, agent_type: str, **kwargs) -> 'AgentBase':
        """등록된 타입으로 에이전트 생성"""
        if agent_type in cls._registry:
            return cls._registry[agent_type](**kwargs)
        raise ValueError(f"Unknown agent type: {agent_type}")
    
    @classmethod
    def get_registered_types(cls) -> List[str]:
        """등록된 에이전트 타입 목록"""
        return list(cls._registry.keys())
    
    @abstractmethod
    def decide_action(self) -> str:
        """다음 행동 결정"""
        pass
    
    @abstractmethod
    def execute_action(self, action: str):
        """행동 실행"""
        pass
    
    def update(self, dt: float = 1.0):
        """상태 업데이트"""
        # 위치 이동
        self._update_position(dt)
        
        # 피로도 업데이트
        self._update_fatigue(dt)
        
        # 애니메이션 업데이트
        self.visual.animation_frame += 1
        
        # 행동 결정 및 실행
        action = self.decide_action()
        self.execute_action(action)
    
    def _update_position(self, dt: float):
        """위치 부드럽게 업데이트"""
        speed = 0.1 * self.visual.animation_speed
        
        dx = self.visual.target_x - self.visual.x
        dy = self.visual.target_y - self.visual.y
        
        if abs(dx) > 0.1 or abs(dy) > 0.1:
            self.state = AgentState.MOVING
            self.visual.x += dx * speed
            self.visual.y += dy * speed
            
            # 방향 설정
            if abs(dx) > abs(dy):
                self.visual.facing = "right" if dx > 0 else "left"
            else:
                self.visual.facing = "front" if dy > 0 else "back"
    
    def _update_fatigue(self, dt: float):
        """피로도 업데이트"""
        if self.state == AgentState.WORKING:
            self.attributes.fatigue = min(1.0, self.attributes.fatigue + 0.001 * dt)
        elif self.state == AgentState.RESTING:
            self.attributes.fatigue = max(0.0, self.attributes.fatigue - 0.01 * dt)
        
        # 피로도가 높으면 집중도 감소
        self.attributes.focus = max(0.2, 1.0 - self.attributes.fatigue * 0.5)
    
    def move_to(self, x: float, y: float):
        """목표 위치로 이동"""
        self.visual.target_x = x
        self.visual.target_y = y
    
    def interact_with(self, other: 'AgentBase', interaction_type: str):
        """다른 에이전트와 상호작용"""
        self.stats['interactions'] += 1
        other.stats['interactions'] += 1
        
        self.interaction_queue.append({
            'type': interaction_type,
            'partner': other.id,
            'timestamp': 0  # 환경에서 설정
        })
    
    def get_effective_skill(self) -> float:
        """현재 유효 스킬 레벨"""
        base = self.attributes.skill_level
        fatigue_penalty = self.attributes.fatigue * 0.3
        focus_bonus = (self.attributes.focus - 0.5) * 0.2
        return max(0.1, min(1.0, base - fatigue_penalty + focus_bonus))
    
    def to_dict(self) -> Dict[str, Any]:
        """상태를 딕셔너리로 변환"""
        return {
            'id': self.id,
            'type': self.agent_type.value,
            'state': self.state.name,
            'position': (self.visual.x, self.visual.y),
            'attributes': {
                'skill': self.attributes.skill_level,
                'experience': self.attributes.experience,
                'fatigue': self.attributes.fatigue,
                'ai_proficiency': self.attributes.ai_proficiency,
            },
            'stats': self.stats,
        }


# ============ 구체적인 에이전트 타입들 ============

@AgentBase.register("developer")
class DeveloperAgent(AgentBase):
    """일반 개발자 에이전트"""
    
    def __init__(self, agent_id: int, **kwargs):
        super().__init__(
            agent_id=agent_id,
            agent_type=AgentType.DEVELOPER,
            visual=VisualProperties(
                color=(100, 149, 237),
                icon="👨‍💻",
                label=f"Dev {agent_id}"
            ),
            **kwargs
        )
    
    def decide_action(self) -> str:
        if self.current_task:
            return "work"
        elif self.interaction_queue:
            return "interact"
        elif self.attributes.fatigue > 0.8:
            return "rest"
        else:
            return "find_task"
    
    def execute_action(self, action: str):
        if action == "work":
            self.state = AgentState.WORKING
            self._work_on_task()
        elif action == "rest":
            self.state = AgentState.RESTING
        elif action == "interact":
            self.state = AgentState.INTERACTING
        else:
            self.state = AgentState.IDLE
    
    def _work_on_task(self):
        if self.current_task:
            progress = self.get_effective_skill() * self.attributes.work_speed * 0.1
            self.task_progress += progress


@AgentBase.register("senior_developer")
class SeniorDeveloperAgent(AgentBase):
    """시니어 개발자 에이전트"""
    
    def __init__(self, agent_id: int, **kwargs):
        attrs = AgentAttributes(
            skill_level=0.8,
            experience=0.9,
            ai_proficiency=0.7,
            communication=0.7,
            helpfulness=0.8,
            quality_focus=0.8,
        )
        super().__init__(
            agent_id=agent_id,
            agent_type=AgentType.SENIOR_DEVELOPER,
            attributes=attrs,
            visual=VisualProperties(
                color=(50, 205, 50),
                icon="👨‍🏫",
                label=f"Senior {agent_id}",
                size=1.1
            ),
            **kwargs
        )
    
    def decide_action(self) -> str:
        # 시니어는 도움 요청 우선 처리
        if self.interaction_queue:
            return "help"
        elif self.current_task:
            return "work"
        else:
            return "review"
    
    def execute_action(self, action: str):
        if action == "help":
            self.state = AgentState.HELPING
            self.stats['help_given'] += 1
        elif action == "work":
            self.state = AgentState.WORKING
            self._work_on_task()
        elif action == "review":
            self.state = AgentState.WORKING
        else:
            self.state = AgentState.IDLE
    
    def _work_on_task(self):
        if self.current_task:
            progress = self.get_effective_skill() * self.attributes.work_speed * 0.12
            self.task_progress += progress


@AgentBase.register("junior_developer")
class JuniorDeveloperAgent(AgentBase):
    """주니어 개발자 에이전트"""
    
    def __init__(self, agent_id: int, **kwargs):
        attrs = AgentAttributes(
            skill_level=0.3,
            experience=0.2,
            learning_rate=0.2,
            ai_proficiency=0.6,  # 주니어는 AI 활용도가 높음
            communication=0.5,
            quality_focus=0.4,
        )
        super().__init__(
            agent_id=agent_id,
            agent_type=AgentType.JUNIOR_DEVELOPER,
            attributes=attrs,
            visual=VisualProperties(
                color=(255, 165, 0),
                icon="👶",
                label=f"Jr {agent_id}",
                size=0.9
            ),
            **kwargs
        )
    
    def decide_action(self) -> str:
        if self.attributes.fatigue > 0.7:
            return "rest"
        elif random.random() < 0.2:  # 자주 도움 요청
            return "ask_help"
        elif self.current_task:
            return "work"
        else:
            return "learn"
    
    def execute_action(self, action: str):
        if action == "work":
            self.state = AgentState.WORKING
            self._work_on_task()
        elif action == "ask_help":
            self.state = AgentState.WAITING
        elif action == "learn":
            self.state = AgentState.WORKING
            self.attributes.skill_level = min(1.0, 
                self.attributes.skill_level + self.attributes.learning_rate * 0.001)
        else:
            self.state = AgentState.IDLE
    
    def _work_on_task(self):
        if self.current_task:
            progress = self.get_effective_skill() * self.attributes.work_speed * 0.08
            self.task_progress += progress


@AgentBase.register("team_lead")
class TeamLeadAgent(AgentBase):
    """팀 리드 에이전트"""
    
    def __init__(self, agent_id: int, **kwargs):
        attrs = AgentAttributes(
            skill_level=0.75,
            experience=0.85,
            communication=0.9,
            helpfulness=0.9,
            collaboration=0.9,
            multitasking=0.7,
        )
        super().__init__(
            agent_id=agent_id,
            agent_type=AgentType.TEAM_LEAD,
            attributes=attrs,
            visual=VisualProperties(
                color=(138, 43, 226),
                icon="👔",
                label=f"Lead {agent_id}",
                size=1.15
            ),
            **kwargs
        )
        self.team_members: List[int] = []
    
    def decide_action(self) -> str:
        if self.interaction_queue:
            return "coordinate"
        elif random.random() < 0.3:
            return "check_team"
        else:
            return "work"
    
    def execute_action(self, action: str):
        if action == "coordinate":
            self.state = AgentState.INTERACTING
        elif action == "check_team":
            self.state = AgentState.MOVING
        else:
            self.state = AgentState.WORKING


@AgentBase.register("qa_engineer")
class QAEngineerAgent(AgentBase):
    """QA 엔지니어 에이전트"""
    
    def __init__(self, agent_id: int, **kwargs):
        attrs = AgentAttributes(
            skill_level=0.7,
            quality_focus=0.95,
            communication=0.6,
        )
        super().__init__(
            agent_id=agent_id,
            agent_type=AgentType.QA_ENGINEER,
            attributes=attrs,
            visual=VisualProperties(
                color=(220, 20, 60),
                icon="🔍",
                label=f"QA {agent_id}",
            ),
            **kwargs
        )
        self.bugs_found = 0
    
    def decide_action(self) -> str:
        return "test"
    
    def execute_action(self, action: str):
        if action == "test":
            self.state = AgentState.WORKING
            # 버그 발견 확률
            if random.random() < self.attributes.quality_focus * 0.1:
                self.bugs_found += 1
                self.stats['bugs_fixed'] += 1


@AgentBase.register("devops")
class DevOpsAgent(AgentBase):
    """DevOps 에이전트"""
    
    def __init__(self, agent_id: int, **kwargs):
        attrs = AgentAttributes(
            skill_level=0.75,
            multitasking=0.8,
            work_speed=1.2,
        )
        super().__init__(
            agent_id=agent_id,
            agent_type=AgentType.DEVOPS,
            attributes=attrs,
            visual=VisualProperties(
                color=(0, 191, 255),
                icon="⚙️",
                label=f"DevOps {agent_id}",
            ),
            **kwargs
        )
    
    def decide_action(self) -> str:
        return "deploy" if random.random() < 0.1 else "monitor"
    
    def execute_action(self, action: str):
        self.state = AgentState.WORKING


@AgentBase.register("manager")
class ManagerAgent(AgentBase):
    """매니저 에이전트"""
    
    def __init__(self, agent_id: int, **kwargs):
        attrs = AgentAttributes(
            communication=0.95,
            collaboration=0.9,
            multitasking=0.8,
        )
        super().__init__(
            agent_id=agent_id,
            agent_type=AgentType.MANAGER,
            attributes=attrs,
            visual=VisualProperties(
                color=(255, 215, 0),
                icon="📋",
                label=f"Mgr {agent_id}",
                size=1.2
            ),
            **kwargs
        )
    
    def decide_action(self) -> str:
        actions = ["plan", "meet", "review", "allocate"]
        return random.choice(actions)
    
    def execute_action(self, action: str):
        self.state = AgentState.INTERACTING if action == "meet" else AgentState.WORKING

