"""
Simulation 클래스
전체 시뮬레이션 관리
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Type
import random
import time

from .agent_base import AgentBase, AgentType, AgentState
from .rule_base import RuleBase, RuleRegistry, RuleConfig, RuleCategory
from .environment import Environment, EnvironmentConfig


@dataclass
class SimulationConfig:
    """시뮬레이션 설정"""
    name: str = "ABM Simulation"
    seed: int = 42
    max_steps: int = 1000
    step_delay: float = 0.0  # 초 단위
    
    # 에이전트 설정
    agent_counts: Dict[str, int] = field(default_factory=lambda: {
        'developer': 10,
        'senior_developer': 3,
        'junior_developer': 5,
        'team_lead': 1,
        'qa_engineer': 2,
    })
    
    # 활성화할 규칙
    active_rules: List[str] = field(default_factory=lambda: [
        'fatigue_recovery',
        'forced_rest',
        'ai_usage',
        'help_request',
        'quality_check',
        'collaboration_boost',
        'morale_effect',
        'task_priority',
    ])
    
    # 규칙 설정
    rule_configs: Dict[str, Dict] = field(default_factory=dict)


class Simulation:
    """메인 시뮬레이션 클래스"""
    
    def __init__(self, 
                 sim_config: SimulationConfig = None,
                 env_config: EnvironmentConfig = None):
        self.config = sim_config or SimulationConfig()
        self.environment = Environment(env_config)
        
        # 랜덤 시드 설정
        random.seed(self.config.seed)
        
        # 상태
        self.current_step = 0
        self.running = False
        self.paused = False
        
        # 규칙 인스턴스
        self.rules: List[RuleBase] = []
        
        # 히스토리
        self.history: List[Dict] = []
        
        # 콜백
        self.on_step_callbacks: List[callable] = []
        self.on_complete_callbacks: List[callable] = []
        
        # 초기화
        self._init_agents()
        self._init_rules()
    
    def _init_agents(self):
        """에이전트 초기화"""
        agent_id = 0
        
        for agent_type, count in self.config.agent_counts.items():
            for _ in range(count):
                try:
                    agent = AgentBase.create(agent_type, agent_id=agent_id)
                    self.environment.add_agent(agent)
                    agent_id += 1
                except ValueError as e:
                    print(f"Warning: {e}")
    
    def _init_rules(self):
        """규칙 초기화"""
        for rule_name in self.config.active_rules:
            try:
                rule_config = self.config.rule_configs.get(rule_name, {})
                config = RuleConfig(
                    enabled=True,
                    parameters=rule_config
                )
                rule = RuleRegistry.create(rule_name, config)
                self.rules.append(rule)
            except ValueError as e:
                print(f"Warning: {e}")
        
        # 우선순위로 정렬
        self.rules.sort(key=lambda r: r.config.priority, reverse=True)
    
    def add_rule(self, rule_name: str, config: Dict = None):
        """규칙 추가"""
        rule_config = RuleConfig(enabled=True, parameters=config or {})
        rule = RuleRegistry.create(rule_name, rule_config)
        self.rules.append(rule)
        self.rules.sort(key=lambda r: r.config.priority, reverse=True)
    
    def remove_rule(self, rule_name: str):
        """규칙 제거"""
        self.rules = [r for r in self.rules if r.name != rule_name]
    
    def toggle_rule(self, rule_name: str) -> bool:
        """규칙 활성화/비활성화 토글"""
        for rule in self.rules:
            if rule.name == rule_name:
                rule.config.enabled = not rule.config.enabled
                return rule.config.enabled
        return False
    
    def add_agent(self, agent_type: str, **kwargs):
        """에이전트 추가"""
        agent_id = len(self.environment.agents)
        agent = AgentBase.create(agent_type, agent_id=agent_id, **kwargs)
        self.environment.add_agent(agent)
        return agent
    
    def remove_agent(self, agent_id: int):
        """에이전트 제거"""
        self.environment.remove_agent(agent_id)
    
    def step(self):
        """한 스텝 실행"""
        if self.current_step >= self.config.max_steps:
            self.running = False
            self._on_complete()
            return
        
        # 환경 업데이트
        self.environment.update()
        
        # 에이전트 업데이트
        for agent in self.environment.agents:
            agent.update()
        
        # 규칙 적용
        for rule in self.rules:
            if not rule.should_apply():
                continue
            
            for agent in self.environment.agents:
                if rule.evaluate(agent, self.environment):
                    rule.apply(agent, self.environment)
        
        # 히스토리 기록
        self._record_history()
        
        # 콜백 호출
        for callback in self.on_step_callbacks:
            callback(self)
        
        self.current_step += 1
    
    def _record_history(self):
        """상태 기록"""
        state = {
            'step': self.current_step,
            'agents': {
                a.id: {
                    'state': a.state.name,
                    'pos': (a.visual.x, a.visual.y),
                    'stats': a.stats.copy(),
                }
                for a in self.environment.agents
            },
            'env_stats': self.environment.get_stats(),
        }
        self.history.append(state)
        
        # 메모리 관리: 최근 1000개만 유지
        if len(self.history) > 1000:
            self.history = self.history[-1000:]
    
    def _on_complete(self):
        """시뮬레이션 완료 콜백"""
        for callback in self.on_complete_callbacks:
            callback(self)
    
    def run(self, steps: int = None):
        """시뮬레이션 실행"""
        self.running = True
        max_steps = steps or self.config.max_steps
        
        while self.running and self.current_step < max_steps:
            if not self.paused:
                self.step()
                
                if self.config.step_delay > 0:
                    time.sleep(self.config.step_delay)
    
    def pause(self):
        """일시정지"""
        self.paused = True
    
    def resume(self):
        """재개"""
        self.paused = False
    
    def reset(self):
        """초기화"""
        random.seed(self.config.seed)
        self.current_step = 0
        self.running = False
        self.paused = False
        self.history = []
        
        # 환경 재초기화
        self.environment = Environment(self.environment.config)
        self._init_agents()
    
    def get_metrics(self) -> Dict:
        """메트릭 계산"""
        if not self.environment.agents:
            return {}
        
        agents = self.environment.agents
        
        return {
            'step': self.current_step,
            'agents': len(agents),
            
            # 상태 분포
            'state_distribution': self._get_state_distribution(),
            
            # 생산성
            'tasks_completed': sum(a.stats['tasks_completed'] for a in agents),
            'avg_task_progress': sum(a.task_progress for a in agents) / len(agents),
            
            # AI
            'total_ai_usage': sum(a.stats['ai_usage'] for a in agents),
            'ai_users': sum(1 for a in agents if a.stats['ai_usage'] > 0),
            
            # 품질
            'total_bugs': sum(a.stats['bugs_introduced'] for a in agents),
            'bugs_fixed': sum(a.stats['bugs_fixed'] for a in agents),
            
            # 협업
            'total_help_given': sum(a.stats['help_given'] for a in agents),
            'total_interactions': sum(a.stats['interactions'] for a in agents),
            
            # 웰빙
            'avg_fatigue': sum(a.attributes.fatigue for a in agents) / len(agents),
            'avg_morale': sum(a.attributes.morale for a in agents) / len(agents),
            
            # 환경
            'env_stats': self.environment.get_stats(),
        }
    
    def _get_state_distribution(self) -> Dict[str, int]:
        """상태 분포"""
        dist = {}
        for agent in self.environment.agents:
            state = agent.state.name
            dist[state] = dist.get(state, 0) + 1
        return dist
    
    def get_available_agent_types(self) -> List[str]:
        """사용 가능한 에이전트 타입"""
        return AgentBase.get_registered_types()
    
    def get_available_rules(self) -> List[Dict]:
        """사용 가능한 규칙"""
        rules = []
        for name, rule_class in RuleRegistry.get_all_rules().items():
            rules.append({
                'name': name,
                'category': rule_class.category.value,
                'description': rule_class.description,
                'enabled': any(r.name == name and r.config.enabled for r in self.rules),
            })
        return rules
    
    def to_dict(self) -> Dict:
        """시뮬레이션 상태를 딕셔너리로"""
        return {
            'config': {
                'name': self.config.name,
                'seed': self.config.seed,
                'max_steps': self.config.max_steps,
            },
            'state': {
                'step': self.current_step,
                'running': self.running,
                'paused': self.paused,
            },
            'environment': self.environment.to_dict(),
            'metrics': self.get_metrics(),
            'rules': [r.to_dict() for r in self.rules],
        }

