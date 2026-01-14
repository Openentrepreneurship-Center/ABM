"""
태스크(Task) 시스템
Task, Backlog, DependencyGraph 구현
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Dict, List, Optional, Set, Tuple

import numpy as np

if TYPE_CHECKING:
    from sim.config import SimulationConfig, TaskAttributesConfig


class TaskState(Enum):
    """태스크 상태"""
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    REWORK = "rework"
    DONE = "done"
    MERGED = "merged"
    DEPLOYED = "deployed"
    BLOCKED = "blocked"


@dataclass
class Task:
    """개별 태스크"""
    task_id: int
    complexity: float  # 1~10
    uncertainty: float  # 0~1
    module: int  # 모듈 ID
    bug_base_prob: float  # 0~1
    rework_multiplier: float  # 1~5
    review_required: bool
    test_required: bool
    
    # 동적 상태
    state: TaskState = TaskState.TODO
    remaining_work: float = 0.0
    initial_work: float = 0.0
    assigned_to: Optional[int] = None  # Developer ID
    reviewer_id: Optional[int] = None  # Reviewer Developer ID
    
    # 결함 관련
    has_bug: bool = False
    bug_detected: bool = False
    bug_detection_step: Optional[int] = None
    
    # 시간 추적
    created_step: int = 0
    started_step: Optional[int] = None
    completed_step: Optional[int] = None
    deployed_step: Optional[int] = None
    
    # AI 관련
    ai_used: bool = False
    ai_usage_intensity: float = 0.0
    
    # 리워크 추적
    rework_count: int = 0
    total_rework_cost: float = 0.0
    
    # 의존성
    dependencies: List[int] = field(default_factory=list)
    dependents: List[int] = field(default_factory=list)
    
    # 리뷰 관련
    review_started_step: Optional[int] = None
    review_comments: int = 0
    
    # 충돌 관련
    conflict_occurred: bool = False
    conflict_resolution_cost: float = 0.0
    
    def __post_init__(self):
        """초기 작업량 계산"""
        if self.remaining_work == 0.0:
            self.remaining_work = self._calculate_initial_work()
            self.initial_work = self.remaining_work
    
    def _calculate_initial_work(self) -> float:
        """복잡도와 불확실성 기반 초기 작업량 계산"""
        base_work = self.complexity * 2  # 복잡도 1당 2 스텝 기본
        uncertainty_factor = 1 + self.uncertainty * 0.5  # 불확실성에 따른 추가
        return base_work * uncertainty_factor
    
    def is_blocked(self, completed_tasks: Set[int]) -> bool:
        """의존성 충족 여부 확인"""
        return not all(dep in completed_tasks for dep in self.dependencies)
    
    def can_start(self, completed_tasks: Set[int]) -> bool:
        """시작 가능 여부"""
        return (
            self.state == TaskState.TODO
            and not self.is_blocked(completed_tasks)
            and self.assigned_to is None
        )
    
    def start(self, developer_id: int, current_step: int) -> None:
        """태스크 시작"""
        self.state = TaskState.IN_PROGRESS
        self.assigned_to = developer_id
        self.started_step = current_step
    
    def progress(self, work_done: float) -> bool:
        """작업 진행, 완료 시 True 반환"""
        self.remaining_work = max(0, self.remaining_work - work_done)
        return self.remaining_work <= 0
    
    def complete(self, current_step: int) -> None:
        """태스크 완료"""
        self.state = TaskState.DONE
        self.completed_step = current_step
    
    def submit_for_review(self, current_step: int) -> None:
        """리뷰 제출"""
        self.state = TaskState.IN_REVIEW
        self.review_started_step = current_step
    
    def approve_review(self, current_step: int) -> None:
        """리뷰 승인"""
        self.state = TaskState.MERGED
        self.completed_step = current_step
    
    def reject_review(self, comments: int = 1) -> None:
        """리뷰 반려"""
        self.state = TaskState.REWORK
        self.review_comments += comments
        self.rework_count += 1
        rework_work = self.initial_work * 0.3 * self.rework_multiplier
        self.remaining_work += rework_work
        self.total_rework_cost += rework_work
    
    def deploy(self, current_step: int) -> None:
        """배포"""
        self.state = TaskState.DEPLOYED
        self.deployed_step = current_step
    
    def introduce_bug(self, rng: np.random.Generator, ai_risk_factor: float = 1.0) -> bool:
        """결함 발생 가능성 체크"""
        bug_prob = self.bug_base_prob * ai_risk_factor
        complexity_factor = 1 + (self.complexity - 5) * 0.05
        uncertainty_factor = 1 + self.uncertainty * 0.3
        final_prob = min(1.0, bug_prob * complexity_factor * uncertainty_factor)
        
        if rng.random() < final_prob:
            self.has_bug = True
            return True
        return False
    
    def detect_bug(self, detection_prob: float, rng: np.random.Generator, 
                   current_step: int) -> bool:
        """결함 탐지 시도"""
        if not self.has_bug or self.bug_detected:
            return False
        
        if rng.random() < detection_prob:
            self.bug_detected = True
            self.bug_detection_step = current_step
            return True
        return False
    
    def get_lead_time(self) -> Optional[int]:
        """리드 타임 계산 (todo -> deployed)"""
        if self.deployed_step is not None:
            return self.deployed_step - self.created_step
        return None
    
    def get_cycle_time(self) -> Optional[int]:
        """사이클 타임 계산 (started -> completed)"""
        if self.completed_step is not None and self.started_step is not None:
            return self.completed_step - self.started_step
        return None
    
    def to_dict(self) -> Dict:
        """딕셔너리 변환"""
        return {
            "task_id": self.task_id,
            "complexity": self.complexity,
            "uncertainty": self.uncertainty,
            "module": self.module,
            "bug_base_prob": self.bug_base_prob,
            "rework_multiplier": self.rework_multiplier,
            "review_required": self.review_required,
            "test_required": self.test_required,
            "state": self.state.value,
            "remaining_work": self.remaining_work,
            "initial_work": self.initial_work,
            "assigned_to": self.assigned_to,
            "has_bug": self.has_bug,
            "bug_detected": self.bug_detected,
            "ai_used": self.ai_used,
            "ai_usage_intensity": self.ai_usage_intensity,
            "rework_count": self.rework_count,
            "lead_time": self.get_lead_time(),
            "cycle_time": self.get_cycle_time(),
        }


class DependencyGraph:
    """태스크 의존성 DAG"""
    
    def __init__(self, num_tasks: int, avg_dependencies: float, 
                 max_depth: int, rng: np.random.Generator):
        self.num_tasks = num_tasks
        self.avg_dependencies = avg_dependencies
        self.max_depth = max_depth
        self.rng = rng
        
        self.dependencies: Dict[int, List[int]] = {}
        self.dependents: Dict[int, List[int]] = {}
        self.levels: Dict[int, int] = {}
        
        self._generate_level_based_dag()
    
    def _generate_level_based_dag(self) -> None:
        """레벨 기반 DAG 생성"""
        # 레벨 할당
        tasks_per_level = self.num_tasks // self.max_depth
        remainder = self.num_tasks % self.max_depth
        
        current_task = 0
        for level in range(self.max_depth):
            count = tasks_per_level + (1 if level < remainder else 0)
            for _ in range(count):
                self.levels[current_task] = level
                self.dependencies[current_task] = []
                self.dependents[current_task] = []
                current_task += 1
        
        # 의존성 생성 (상위 레벨에서 하위 레벨로만)
        for task_id in range(self.num_tasks):
            level = self.levels[task_id]
            if level == 0:
                continue  # 첫 레벨은 의존성 없음
            
            # 평균 의존성 수만큼 이전 레벨에서 선택
            num_deps = max(0, int(self.rng.poisson(self.avg_dependencies)))
            
            # 이전 레벨의 태스크들
            prev_level_tasks = [
                t for t, l in self.levels.items() 
                if l < level and l >= max(0, level - 2)  # 최대 2레벨 위까지
            ]
            
            if prev_level_tasks and num_deps > 0:
                num_deps = min(num_deps, len(prev_level_tasks))
                deps = self.rng.choice(prev_level_tasks, size=num_deps, replace=False)
                self.dependencies[task_id] = list(deps)
                
                for dep in deps:
                    self.dependents[dep].append(task_id)
    
    def get_dependencies(self, task_id: int) -> List[int]:
        """태스크의 선행 의존성 반환"""
        return self.dependencies.get(task_id, [])
    
    def get_dependents(self, task_id: int) -> List[int]:
        """태스크에 의존하는 후행 태스크 반환"""
        return self.dependents.get(task_id, [])
    
    def get_level(self, task_id: int) -> int:
        """태스크의 레벨 반환"""
        return self.levels.get(task_id, 0)
    
    def get_all_ancestors(self, task_id: int) -> Set[int]:
        """모든 선행 태스크(재귀적) 반환"""
        ancestors = set()
        to_visit = list(self.dependencies.get(task_id, []))
        
        while to_visit:
            dep = to_visit.pop()
            if dep not in ancestors:
                ancestors.add(dep)
                to_visit.extend(self.dependencies.get(dep, []))
        
        return ancestors
    
    def get_critical_path(self) -> List[int]:
        """크리티컬 패스 계산 (가장 긴 경로)"""
        # 각 노드까지의 최장 경로 길이
        longest_path = {t: 0 for t in range(self.num_tasks)}
        predecessor = {t: None for t in range(self.num_tasks)}
        
        # 레벨 순서로 처리
        for level in range(self.max_depth):
            tasks_in_level = [t for t, l in self.levels.items() if l == level]
            for task_id in tasks_in_level:
                for dep in self.dependencies.get(task_id, []):
                    if longest_path[dep] + 1 > longest_path[task_id]:
                        longest_path[task_id] = longest_path[dep] + 1
                        predecessor[task_id] = dep
        
        # 가장 긴 경로의 끝점 찾기
        end_task = max(range(self.num_tasks), key=lambda t: longest_path[t])
        
        # 경로 역추적
        path = [end_task]
        current = end_task
        while predecessor[current] is not None:
            current = predecessor[current]
            path.append(current)
        
        return list(reversed(path))


class Backlog:
    """태스크 백로그 관리"""
    
    def __init__(self, config: "SimulationConfig", rng: np.random.Generator):
        self.config = config
        self.rng = rng
        self.tasks: Dict[int, Task] = {}
        self.completed_task_ids: Set[int] = set()
        self.deployed_task_ids: Set[int] = set()
        
        # 의존성 그래프 생성
        self.dependency_graph = DependencyGraph(
            num_tasks=config.num_tasks,
            avg_dependencies=config.dependency.avg_dependencies,
            max_depth=config.dependency.max_depth,
            rng=rng
        )
        
        # 태스크 생성
        self._generate_tasks()
    
    def _generate_tasks(self) -> None:
        """태스크 생성"""
        task_config = self.config.task_attributes
        
        for task_id in range(self.config.num_tasks):
            # 속성 샘플링
            complexity = task_config.complexity.sample(self.rng)
            uncertainty = task_config.uncertainty.sample(self.rng)
            bug_base_prob = task_config.bug_base_prob.sample(self.rng)
            rework_multiplier = task_config.rework_multiplier.sample(self.rng)
            
            # 모듈 할당
            module = task_id % task_config.num_modules
            
            # 리뷰/테스트 필요 여부
            review_required = self.rng.random() < task_config.review_required_prob
            test_required = self.rng.random() < task_config.test_required_prob
            
            # 의존성 가져오기
            dependencies = self.dependency_graph.get_dependencies(task_id)
            dependents = self.dependency_graph.get_dependents(task_id)
            
            task = Task(
                task_id=task_id,
                complexity=complexity,
                uncertainty=uncertainty,
                module=module,
                bug_base_prob=bug_base_prob,
                rework_multiplier=rework_multiplier,
                review_required=review_required,
                test_required=test_required,
                dependencies=dependencies,
                dependents=dependents,
            )
            
            self.tasks[task_id] = task
    
    def get_task(self, task_id: int) -> Optional[Task]:
        """태스크 조회"""
        return self.tasks.get(task_id)
    
    def get_available_tasks(self) -> List[Task]:
        """시작 가능한 태스크 목록"""
        return [
            task for task in self.tasks.values()
            if task.can_start(self.completed_task_ids)
        ]
    
    def get_tasks_by_state(self, state: TaskState) -> List[Task]:
        """상태별 태스크 조회"""
        return [task for task in self.tasks.values() if task.state == state]
    
    def get_tasks_by_module(self, module: int) -> List[Task]:
        """모듈별 태스크 조회"""
        return [task for task in self.tasks.values() if task.module == module]
    
    def get_in_progress_by_module(self, module: int) -> List[Task]:
        """모듈별 진행 중 태스크"""
        return [
            task for task in self.tasks.values()
            if task.module == module and task.state == TaskState.IN_PROGRESS
        ]
    
    def mark_completed(self, task_id: int) -> None:
        """태스크 완료 표시"""
        self.completed_task_ids.add(task_id)
    
    def mark_deployed(self, task_id: int) -> None:
        """태스크 배포 표시"""
        self.deployed_task_ids.add(task_id)
    
    def get_wip_count(self) -> int:
        """진행 중 태스크 수"""
        return len([
            t for t in self.tasks.values()
            if t.state in [TaskState.IN_PROGRESS, TaskState.IN_REVIEW, TaskState.REWORK]
        ])
    
    def get_throughput(self, step: int, window: int = 10) -> float:
        """처리량 (최근 N 스텝에서 완료된 태스크 수)"""
        count = sum(
            1 for t in self.tasks.values()
            if t.deployed_step is not None 
            and step - window <= t.deployed_step <= step
        )
        return count / window
    
    def get_avg_lead_time(self) -> Optional[float]:
        """평균 리드 타임"""
        lead_times = [
            t.get_lead_time() for t in self.tasks.values()
            if t.get_lead_time() is not None
        ]
        return np.mean(lead_times) if lead_times else None
    
    def get_defect_rate(self) -> float:
        """결함 비율 (배포 후 발견된 결함 / 배포된 태스크)"""
        deployed = [t for t in self.tasks.values() if t.state == TaskState.DEPLOYED]
        if not deployed:
            return 0.0
        
        defects = sum(1 for t in deployed if t.has_bug and not t.bug_detected)
        return defects / len(deployed)
    
    def get_rework_rate(self) -> float:
        """리워크 비율"""
        total = len(self.tasks)
        if total == 0:
            return 0.0
        
        reworked = sum(1 for t in self.tasks.values() if t.rework_count > 0)
        return reworked / total
    
    def get_summary_stats(self) -> Dict:
        """요약 통계"""
        return {
            "total_tasks": len(self.tasks),
            "todo": len(self.get_tasks_by_state(TaskState.TODO)),
            "in_progress": len(self.get_tasks_by_state(TaskState.IN_PROGRESS)),
            "in_review": len(self.get_tasks_by_state(TaskState.IN_REVIEW)),
            "rework": len(self.get_tasks_by_state(TaskState.REWORK)),
            "done": len(self.get_tasks_by_state(TaskState.DONE)),
            "merged": len(self.get_tasks_by_state(TaskState.MERGED)),
            "deployed": len(self.get_tasks_by_state(TaskState.DEPLOYED)),
            "wip": self.get_wip_count(),
            "avg_lead_time": self.get_avg_lead_time(),
            "defect_rate": self.get_defect_rate(),
            "rework_rate": self.get_rework_rate(),
        }

