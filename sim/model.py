"""
ProjectModel - 메인 시뮬레이션 모델
Mesa 기반 ABM 핵심 클래스
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import numpy as np
from mesa import Model
from mesa.time import StagedActivation
from mesa.datacollection import DataCollector

from sim.config import SimulationConfig, load_config, get_default_config
from sim.agents import DeveloperAgent, DeveloperAttributes, DeveloperState
from sim.tasks import Backlog, Task, TaskState
from sim.network import CollaborationNetwork, create_network
from sim.policies import (
    get_task_selection_policy,
    get_ai_usage_policy,
    get_review_policy,
    get_help_policy,
    get_integration_policy,
)


class ProjectModel(Model):
    """
    프로젝트 시뮬레이션 모델
    
    개발자들이 AI 도구를 사용하여 협업하며 프로젝트를 수행하는 과정을 시뮬레이션
    """
    
    def __init__(self, config: Optional[Union[SimulationConfig, str, Path]] = None):
        super().__init__()
        
        # 설정 로드
        if config is None:
            self.config = get_default_config()
        elif isinstance(config, (str, Path)):
            self.config = load_config(config)
        else:
            self.config = config
        
        # 랜덤 생성기 초기화
        self.rng = np.random.default_rng(self.config.seed)
        
        # 개발자 리스트
        self.developers: List[DeveloperAgent] = []
        self._developer_map: Dict[int, DeveloperAgent] = {}
        
        # 협업 네트워크 생성
        self.network = create_network(
            self.config.num_developers,
            self.config.network,
            self.rng
        )
        
        # 태스크 백로그 생성
        self.backlog = Backlog(self.config, self.rng)
        
        # 정책 초기화
        self._init_policies()
        
        # 스케줄러 초기화 (StagedActivation)
        # shuffle=False로 설정하여 재현성 보장
        stage_list = [
            "stage_task_selection",
            "stage_work",
            "stage_interaction",
            "stage_quality",
            "stage_integration",
            "stage_metrics",
        ]
        self.schedule = StagedActivation(self, stage_list=stage_list, shuffle=False)
        
        # 개발자 에이전트 생성
        self._create_developers()
        
        # 데이터 수집기 초기화
        self._init_data_collector()
        
        # 실행 상태
        self.running = True
        self.current_step = 0
    
    def _init_policies(self) -> None:
        """정책 초기화"""
        self.task_selection_policy = get_task_selection_policy(
            self.config.policies.task_selection, self
        )
        self.ai_policy = get_ai_usage_policy(
            self.config.policies.ai_usage, self
        )
        self.review_policy = get_review_policy(
            self.config.policies.review, self
        )
        self.help_policy = get_help_policy(
            self.config.policies.help, self
        )
        self.integration_policy = get_integration_policy(
            self.config.policies.integration, self
        )
    
    def _create_developers(self) -> None:
        """개발자 에이전트 생성"""
        dev_config = self.config.developer_attributes
        
        for i in range(self.config.num_developers):
            # 속성 샘플링
            attrs = DeveloperAttributes(
                skill_general=dev_config.skill_general.sample(self.rng),
                skill_domain=dev_config.skill_domain.sample(self.rng),
                skill_testing=dev_config.skill_testing.sample(self.rng),
                experience_years=dev_config.experience_years.sample(self.rng),
                comm_efficiency=dev_config.comm_efficiency.sample(self.rng),
                help_seeking=dev_config.help_seeking.sample(self.rng),
                help_giving=dev_config.help_giving.sample(self.rng),
                review_strictness=dev_config.review_strictness.sample(self.rng),
                pairing_tendency=dev_config.pairing_tendency.sample(self.rng),
                ai_usage_rate=dev_config.ai_usage_rate.sample(self.rng),
                ai_proficiency=dev_config.ai_proficiency.sample(self.rng),
                verification_rigor=dev_config.verification_rigor.sample(self.rng),
                prompt_quality=dev_config.prompt_quality.sample(self.rng),
                ai_risk_tolerance=dev_config.ai_risk_tolerance.sample(self.rng),
                context_switch_cost=dev_config.context_switch_cost.sample(self.rng),
                fatigue=dev_config.fatigue_initial.sample(self.rng),
                learning_rate=dev_config.learning_rate.sample(self.rng),
            )
            
            agent = DeveloperAgent(i, self, attrs)
            self.developers.append(agent)
            self._developer_map[i] = agent
            self.schedule.add(agent)
    
    def _init_data_collector(self) -> None:
        """데이터 수집기 초기화"""
        self.datacollector = DataCollector(
            model_reporters={
                "step": lambda m: m.current_step,
                "throughput": self._get_throughput,
                "wip": lambda m: m.backlog.get_wip_count(),
                "avg_lead_time": lambda m: m.backlog.get_avg_lead_time(),
                "rework_rate": lambda m: m.backlog.get_rework_rate(),
                "defect_rate": lambda m: m.backlog.get_defect_rate(),
                "tasks_todo": lambda m: len(m.backlog.get_tasks_by_state(TaskState.TODO)),
                "tasks_in_progress": lambda m: len(m.backlog.get_tasks_by_state(TaskState.IN_PROGRESS)),
                "tasks_in_review": lambda m: len(m.backlog.get_tasks_by_state(TaskState.IN_REVIEW)),
                "tasks_deployed": lambda m: len(m.backlog.get_tasks_by_state(TaskState.DEPLOYED)),
                "ai_usage_count": lambda m: sum(d.ai_usage_count for d in m.developers),
                "ai_usage_rate": self._get_ai_usage_rate,
                "help_events": lambda m: sum(d.help_given_count for d in m.developers),
                "review_events": lambda m: sum(d.reviews_done for d in m.developers),
                "bugs_introduced": lambda m: sum(d.bugs_introduced for d in m.developers),
                "bugs_detected": lambda m: sum(d.bugs_detected for d in m.developers),
                "avg_fatigue": lambda m: np.mean([d.attrs.fatigue for d in m.developers]),
                "avg_ai_proficiency": lambda m: np.mean([d.attrs.ai_proficiency for d in m.developers]),
                "idle_developers": lambda m: sum(1 for d in m.developers if d.state == DeveloperState.IDLE),
                "working_developers": lambda m: sum(1 for d in m.developers if d.state == DeveloperState.WORKING),
            },
            agent_reporters={
                "developer_id": lambda a: a.developer_id,
                "state": lambda a: a.state.value,
                "tasks_completed": lambda a: a.tasks_completed,
                "ai_usage_count": lambda a: a.ai_usage_count,
                "fatigue": lambda a: a.attrs.fatigue,
            }
        )
    
    def _get_throughput(self) -> float:
        """처리량 계산"""
        return self.backlog.get_throughput(self.current_step)
    
    def _get_ai_usage_rate(self) -> float:
        """AI 사용 비율"""
        total_ai = sum(d.ai_usage_count for d in self.developers)
        total_work = sum(d.tasks_completed for d in self.developers)
        
        if total_work == 0:
            return 0.0
        return total_ai / max(1, total_work)
    
    def get_developer(self, developer_id: int) -> Optional[DeveloperAgent]:
        """개발자 에이전트 조회"""
        return self._developer_map.get(developer_id)
    
    def step(self) -> None:
        """시뮬레이션 한 스텝 진행"""
        self.current_step += 1
        
        # 스케줄러 스텝 (StagedActivation)
        self.schedule.step()
        
        # 데이터 수집
        self.datacollector.collect(self)
        
        # 종료 조건 체크
        if self._check_termination():
            self.running = False
    
    def _check_termination(self) -> bool:
        """종료 조건 확인"""
        # 스텝 수 초과
        if self.current_step >= self.config.num_steps:
            return True
        
        # 모든 태스크 완료
        deployed = len(self.backlog.get_tasks_by_state(TaskState.DEPLOYED))
        if deployed >= self.config.num_tasks:
            return True
        
        return False
    
    def run(self, steps: Optional[int] = None) -> None:
        """시뮬레이션 실행"""
        max_steps = steps or self.config.num_steps
        
        while self.running and self.current_step < max_steps:
            self.step()
    
    def get_model_vars_dataframe(self):
        """모델 변수 DataFrame 반환"""
        return self.datacollector.get_model_vars_dataframe()
    
    def get_agent_vars_dataframe(self):
        """에이전트 변수 DataFrame 반환"""
        return self.datacollector.get_agent_vars_dataframe()
    
    def get_summary_stats(self) -> Dict[str, Any]:
        """시뮬레이션 요약 통계"""
        task_stats = self.backlog.get_summary_stats()
        network_stats = self.network.get_network_stats()
        
        return {
            "config": {
                "seed": self.config.seed,
                "num_developers": self.config.num_developers,
                "num_tasks": self.config.num_tasks,
                "num_steps": self.config.num_steps,
            },
            "execution": {
                "final_step": self.current_step,
                "completed": not self.running,
            },
            "tasks": task_stats,
            "network": network_stats,
            "developers": {
                "total": len(self.developers),
                "total_tasks_completed": sum(d.tasks_completed for d in self.developers),
                "total_work_done": sum(d.total_work_done for d in self.developers),
                "total_ai_usage": sum(d.ai_usage_count for d in self.developers),
                "total_help_given": sum(d.help_given_count for d in self.developers),
                "total_reviews": sum(d.reviews_done for d in self.developers),
                "total_bugs_introduced": sum(d.bugs_introduced for d in self.developers),
                "total_bugs_detected": sum(d.bugs_detected for d in self.developers),
            },
            "kpis": {
                "throughput": self.backlog.get_throughput(self.current_step),
                "avg_lead_time": self.backlog.get_avg_lead_time(),
                "wip": self.backlog.get_wip_count(),
                "rework_rate": self.backlog.get_rework_rate(),
                "defect_rate": self.backlog.get_defect_rate(),
                "ai_usage_intensity": self._get_ai_usage_rate(),
            }
        }

