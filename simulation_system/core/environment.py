"""
Environment 시스템
시뮬레이션 환경 설정 및 관리
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum, auto
import random
import json


class EnvironmentType(Enum):
    """환경 타입"""
    OFFICE = "office"
    OPEN_SPACE = "open_space"
    REMOTE = "remote"
    HYBRID = "hybrid"
    FACTORY = "factory"
    LAB = "lab"


class LayoutType(Enum):
    """레이아웃 타입"""
    GRID = "grid"
    ORGANIC = "organic"
    CLUSTER = "cluster"
    HIERARCHY = "hierarchy"
    RANDOM = "random"


@dataclass
class EnvironmentConfig:
    """환경 설정"""
    name: str = "Default Office"
    env_type: EnvironmentType = EnvironmentType.OFFICE
    layout: LayoutType = LayoutType.GRID
    
    # 공간 설정
    width: int = 800
    height: int = 600
    bounds: Tuple[int, int, int, int] = (50, 50, 750, 550)
    
    # 시각화 설정
    grid_size: int = 50
    isometric: bool = True
    show_grid: bool = True
    
    # 환경 효과
    noise_level: float = 0.3          # 소음 레벨 (집중도 영향)
    lighting: float = 0.8             # 조명 (피로도 영향)
    temperature: float = 0.5          # 온도 (쾌적함)
    
    # 시설
    num_desks: int = 20
    num_meeting_rooms: int = 2
    num_rest_areas: int = 1
    
    # 네트워크 설정
    network_type: str = "small_world"
    network_density: float = 0.3
    
    # 태스크 설정
    task_generation_rate: float = 0.1
    task_complexity_range: Tuple[float, float] = (0.2, 0.9)


@dataclass
class Workspace:
    """작업 공간 (책상, 회의실 등)"""
    id: int
    ws_type: str  # "desk", "meeting_room", "rest_area"
    x: float
    y: float
    width: float
    height: float
    capacity: int = 1
    occupants: List[int] = field(default_factory=list)
    
    def is_available(self) -> bool:
        return len(self.occupants) < self.capacity
    
    def occupy(self, agent_id: int):
        if self.is_available():
            self.occupants.append(agent_id)
            return True
        return False
    
    def leave(self, agent_id: int):
        if agent_id in self.occupants:
            self.occupants.remove(agent_id)


@dataclass
class Task:
    """태스크"""
    id: int
    name: str
    complexity: float
    priority: int
    required_skills: List[str] = field(default_factory=list)
    assigned_to: Optional[int] = None
    progress: float = 0.0
    completed: bool = False
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'name': self.name,
            'complexity': self.complexity,
            'priority': self.priority,
            'assigned_to': self.assigned_to,
            'progress': self.progress,
            'completed': self.completed,
        }


class Environment:
    """시뮬레이션 환경"""
    
    def __init__(self, config: EnvironmentConfig = None):
        self.config = config or EnvironmentConfig()
        self.agents: List['AgentBase'] = []
        self.workspaces: List[Workspace] = []
        self.tasks: List[Task] = []
        self.task_counter = 0
        
        # 통계
        self.stats = {
            'total_tasks_created': 0,
            'total_tasks_completed': 0,
            'total_interactions': 0,
            'total_ai_usage': 0,
            'total_bugs': 0,
        }
        
        # 시간
        self.current_step = 0
        self.time_of_day = 0.0  # 0-24
        
        # 초기화
        self._init_workspaces()
    
    def _init_workspaces(self):
        """작업 공간 초기화"""
        layout = self.config.layout
        
        if layout == LayoutType.GRID:
            self._create_grid_layout()
        elif layout == LayoutType.CLUSTER:
            self._create_cluster_layout()
        elif layout == LayoutType.ORGANIC:
            self._create_organic_layout()
        else:
            self._create_grid_layout()
    
    def _create_grid_layout(self):
        """그리드 레이아웃 생성"""
        cols = 5
        rows = (self.config.num_desks + cols - 1) // cols
        
        desk_w, desk_h = 120, 80
        margin_x, margin_y = 30, 40
        
        start_x = self.config.bounds[0] + margin_x
        start_y = self.config.bounds[1] + margin_y
        
        for i in range(self.config.num_desks):
            col = i % cols
            row = i // cols
            
            x = start_x + col * (desk_w + margin_x)
            y = start_y + row * (desk_h + margin_y)
            
            self.workspaces.append(Workspace(
                id=i,
                ws_type="desk",
                x=x, y=y,
                width=desk_w, height=desk_h
            ))
        
        # 회의실 추가
        for i in range(self.config.num_meeting_rooms):
            self.workspaces.append(Workspace(
                id=100 + i,
                ws_type="meeting_room",
                x=self.config.bounds[2] - 150,
                y=self.config.bounds[1] + i * 150,
                width=130, height=120,
                capacity=6
            ))
        
        # 휴게실 추가
        self.workspaces.append(Workspace(
            id=200,
            ws_type="rest_area",
            x=self.config.bounds[0],
            y=self.config.bounds[3] - 100,
            width=200, height=80,
            capacity=10
        ))
    
    def _create_cluster_layout(self):
        """클러스터 레이아웃 생성"""
        clusters = 4
        desks_per_cluster = self.config.num_desks // clusters
        
        cluster_centers = [
            (200, 150), (500, 150),
            (200, 400), (500, 400)
        ]
        
        desk_id = 0
        for cx, cy in cluster_centers:
            for i in range(desks_per_cluster):
                angle = (2 * 3.14159 / desks_per_cluster) * i
                radius = 80
                x = cx + radius * (1 if i % 2 == 0 else -1) * (0.5 + (i % 3) * 0.3)
                y = cy + radius * (1 if (i // 2) % 2 == 0 else -1) * (0.5 + (i % 3) * 0.3)
                
                self.workspaces.append(Workspace(
                    id=desk_id,
                    ws_type="desk",
                    x=x, y=y,
                    width=100, height=70
                ))
                desk_id += 1
    
    def _create_organic_layout(self):
        """유기적 레이아웃 생성"""
        import math
        
        for i in range(self.config.num_desks):
            # 골든 앵글 배치
            angle = i * 2.39996  # golden angle
            radius = 50 + math.sqrt(i) * 40
            
            cx = self.config.width / 2
            cy = self.config.height / 2
            
            x = cx + radius * math.cos(angle)
            y = cy + radius * math.sin(angle)
            
            # 경계 확인
            x = max(self.config.bounds[0], min(self.config.bounds[2] - 100, x))
            y = max(self.config.bounds[1], min(self.config.bounds[3] - 70, y))
            
            self.workspaces.append(Workspace(
                id=i,
                ws_type="desk",
                x=x, y=y,
                width=100, height=70
            ))
    
    def add_agent(self, agent: 'AgentBase'):
        """에이전트 추가"""
        agent.environment = self
        self.agents.append(agent)
        
        # 책상 할당
        desks = [ws for ws in self.workspaces if ws.ws_type == "desk" and ws.is_available()]
        if desks:
            desk = desks[0]
            desk.occupy(agent.id)
            agent.desk_position = (desk.x + desk.width/2, desk.y + desk.height/2)
            agent.visual.x = agent.desk_position[0]
            agent.visual.y = agent.desk_position[1]
            agent.visual.target_x = agent.visual.x
            agent.visual.target_y = agent.visual.y
    
    def remove_agent(self, agent_id: int):
        """에이전트 제거"""
        self.agents = [a for a in self.agents if a.id != agent_id]
        for ws in self.workspaces:
            ws.leave(agent_id)
    
    def get_agent(self, agent_id: int) -> Optional['AgentBase']:
        """에이전트 조회"""
        for agent in self.agents:
            if agent.id == agent_id:
                return agent
        return None
    
    def create_task(self, name: str = None, complexity: float = None, priority: int = None) -> Task:
        """태스크 생성"""
        task = Task(
            id=self.task_counter,
            name=name or f"Task-{self.task_counter}",
            complexity=complexity or random.uniform(*self.config.task_complexity_range),
            priority=priority or random.randint(1, 5)
        )
        self.tasks.append(task)
        self.task_counter += 1
        self.stats['total_tasks_created'] += 1
        return task
    
    def get_available_tasks(self) -> List[Dict]:
        """사용 가능한 태스크 목록"""
        return [t.to_dict() for t in self.tasks 
                if not t.completed and t.assigned_to is None]
    
    def complete_task(self, task_id: int):
        """태스크 완료"""
        for task in self.tasks:
            if task.id == task_id:
                task.completed = True
                task.progress = 1.0
                self.stats['total_tasks_completed'] += 1
                break
    
    def get_environment_effects(self) -> Dict[str, float]:
        """환경 효과 계산"""
        # 시간대에 따른 효과
        hour = self.time_of_day
        
        # 오전/오후 생산성 곡선
        if 9 <= hour <= 11 or 14 <= hour <= 16:
            productivity_mod = 1.1
        elif 12 <= hour <= 13:  # 점심
            productivity_mod = 0.7
        else:
            productivity_mod = 1.0
        
        return {
            'productivity': productivity_mod * (1 - self.config.noise_level * 0.2),
            'fatigue_rate': (1 - self.config.lighting * 0.3),
            'comfort': self.config.temperature,
        }
    
    def update(self):
        """환경 업데이트"""
        self.current_step += 1
        self.time_of_day = (self.time_of_day + 0.1) % 24
        
        # 태스크 자동 생성
        if random.random() < self.config.task_generation_rate:
            self.create_task()
        
        # 통계 업데이트
        self.stats['total_ai_usage'] = sum(a.stats['ai_usage'] for a in self.agents)
        self.stats['total_interactions'] = sum(a.stats['interactions'] for a in self.agents)
    
    def get_stats(self) -> Dict:
        """환경 통계"""
        return {
            **self.stats,
            'num_agents': len(self.agents),
            'num_tasks': len(self.tasks),
            'tasks_in_progress': len([t for t in self.tasks if t.assigned_to and not t.completed]),
            'current_step': self.current_step,
            'time_of_day': f"{int(self.time_of_day):02d}:{int((self.time_of_day % 1) * 60):02d}",
        }
    
    def to_dict(self) -> Dict:
        """환경 상태를 딕셔너리로"""
        return {
            'config': {
                'name': self.config.name,
                'type': self.config.env_type.value,
                'layout': self.config.layout.value,
                'size': (self.config.width, self.config.height),
            },
            'workspaces': [
                {'id': ws.id, 'type': ws.ws_type, 
                 'pos': (ws.x, ws.y), 'occupants': ws.occupants}
                for ws in self.workspaces
            ],
            'agents': [a.to_dict() for a in self.agents],
            'tasks': [t.to_dict() for t in self.tasks],
            'stats': self.get_stats(),
        }
    
    def save(self, filepath: str):
        """환경 저장"""
        with open(filepath, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    @classmethod
    def load(cls, filepath: str) -> 'Environment':
        """환경 로드"""
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        config = EnvironmentConfig(
            name=data['config']['name'],
            env_type=EnvironmentType(data['config']['type']),
            layout=LayoutType(data['config']['layout']),
        )
        
        return cls(config)

