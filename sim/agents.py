"""
개발자 에이전트(DeveloperAgent)
개발자의 속성, 상태, 행동 정의
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Dict, List, Optional, Set, Tuple, Any

import numpy as np
from mesa import Agent

if TYPE_CHECKING:
    from sim.model import ProjectModel
    from sim.tasks import Task


class DeveloperState(Enum):
    """개발자 상태"""
    IDLE = "idle"
    WORKING = "working"
    BLOCKED = "blocked"
    REVIEWING = "reviewing"
    HELPING = "helping"
    WAITING_REVIEW = "waiting_review"
    RESOLVING_CONFLICT = "resolving_conflict"


@dataclass
class DeveloperAttributes:
    """개발자 속성 저장 클래스"""
    # 역량/도메인
    skill_general: float = 0.5
    skill_domain: float = 0.5
    skill_testing: float = 0.5
    experience_years: float = 5.0
    
    # 커뮤니케이션/협업
    comm_efficiency: float = 0.5
    help_seeking: float = 0.5
    help_giving: float = 0.5
    review_strictness: float = 0.5
    pairing_tendency: float = 0.4
    
    # AI 사용 관련
    ai_usage_rate: float = 0.5
    ai_proficiency: float = 0.5
    verification_rigor: float = 0.4
    prompt_quality: float = 0.5
    ai_risk_tolerance: float = 0.4
    
    # 작업 방식/인지
    context_switch_cost: float = 0.33
    fatigue: float = 0.1
    learning_rate: float = 0.25
    
    def to_dict(self) -> Dict[str, float]:
        """딕셔너리 변환"""
        return {
            "skill_general": self.skill_general,
            "skill_domain": self.skill_domain,
            "skill_testing": self.skill_testing,
            "experience_years": self.experience_years,
            "comm_efficiency": self.comm_efficiency,
            "help_seeking": self.help_seeking,
            "help_giving": self.help_giving,
            "review_strictness": self.review_strictness,
            "pairing_tendency": self.pairing_tendency,
            "ai_usage_rate": self.ai_usage_rate,
            "ai_proficiency": self.ai_proficiency,
            "verification_rigor": self.verification_rigor,
            "prompt_quality": self.prompt_quality,
            "ai_risk_tolerance": self.ai_risk_tolerance,
            "context_switch_cost": self.context_switch_cost,
            "fatigue": self.fatigue,
            "learning_rate": self.learning_rate,
        }


class DeveloperAgent(Agent):
    """개발자 에이전트"""
    
    def __init__(self, unique_id: int, model: "ProjectModel", 
                 attributes: DeveloperAttributes):
        super().__init__(unique_id, model)
        self.developer_id = unique_id
        self.attrs = attributes
        
        # 동적 상태
        self.state = DeveloperState.IDLE
        self.current_task_id: Optional[int] = None
        self.previous_task_id: Optional[int] = None
        self.previous_module: Optional[int] = None
        
        # 모듈 전문성 (경험 기반 축적)
        self.module_expertise: Dict[int, float] = {}
        
        # 작업 통계
        self.tasks_completed: int = 0
        self.tasks_in_progress: int = 0
        self.total_work_done: float = 0.0
        self.ai_usage_count: int = 0
        self.help_given_count: int = 0
        self.help_received_count: int = 0
        self.reviews_done: int = 0
        self.bugs_introduced: int = 0
        self.bugs_detected: int = 0
        
        # 질문/도움 대기열
        self.pending_help_requests: List[Tuple[int, int]] = []  # (requester_id, task_id)
        self.waiting_for_help: bool = False
        self.help_wait_steps: int = 0
        
        # 리뷰 대기열
        self.pending_reviews: List[int] = []  # task_ids
        self.reviewing_task_id: Optional[int] = None
        
        # 충돌 관련
        self.conflict_resolution_remaining: float = 0.0
        
        # 페어링
        self.pair_partner_id: Optional[int] = None
        self.is_pair_driver: bool = False
    
    @property
    def rng(self) -> np.random.Generator:
        """모델의 랜덤 생성기 접근"""
        return self.model.rng
    
    def get_base_velocity(self) -> float:
        """기본 작업 속도 계산"""
        skill_factor = (
            self.attrs.skill_general * 0.5 + 
            self.attrs.skill_domain * 0.3 + 
            self.attrs.experience_years / 10 * 0.2
        )
        fatigue_penalty = 1 - self.attrs.fatigue * 0.3
        return skill_factor * fatigue_penalty
    
    def calculate_work_velocity(self, task: "Task", using_ai: bool = False) -> float:
        """실제 작업 속도 계산"""
        base_velocity = self.get_base_velocity()
        
        # 컨텍스트 스위칭 비용
        context_penalty = 1.0
        if self.previous_module is not None and task.module != self.previous_module:
            context_penalty = 1 - self.attrs.context_switch_cost * 0.3
        
        # AI 사용 효과
        ai_speed_factor = 1.0
        if using_ai:
            ai_effect = self.model.config.ai_effects.speed_gain
            proficiency_factor = self.attrs.ai_proficiency * self.attrs.prompt_quality
            ai_speed_factor = 1 + ai_effect * proficiency_factor
            
            # 검증 비용
            if self.attrs.verification_rigor > 0:
                verification_cost = (
                    self.model.config.ai_effects.verification_speed_penalty 
                    * self.attrs.verification_rigor
                )
                ai_speed_factor *= (1 - verification_cost)
        
        # 복잡도/불확실성 영향
        complexity_factor = 1 / (1 + (task.complexity - 5) * 0.05)
        uncertainty_factor = 1 - task.uncertainty * 0.2
        
        # 모듈 전문성
        expertise = self.module_expertise.get(task.module, 0.3)
        expertise_factor = 0.8 + expertise * 0.4
        
        # 최종 속도
        velocity = (
            base_velocity 
            * context_penalty 
            * ai_speed_factor 
            * complexity_factor 
            * uncertainty_factor
            * expertise_factor
        )
        
        return max(0.1, velocity)
    
    def should_use_ai(self, task: "Task") -> bool:
        """AI 사용 여부 결정"""
        return self.model.ai_policy.should_use_ai(self, task)
    
    def decide_to_seek_help(self, task: "Task") -> bool:
        """도움 요청 여부 결정"""
        # 블로킹 조건 체크
        is_blocked = (
            task.uncertainty > 0.7 or
            (task.complexity > 7 and self.attrs.skill_domain < 0.4)
        )
        
        if not is_blocked:
            return False
        
        # help_seeking 성향에 따른 확률
        seek_prob = self.attrs.help_seeking * (1 + task.complexity / 10)
        return self.rng.random() < seek_prob
    
    def request_help(self, task: "Task") -> Optional[int]:
        """도움 요청"""
        helper_id = self.model.help_policy.find_helper(self, task)
        
        if helper_id is not None:
            helper = self.model.get_developer(helper_id)
            if helper:
                helper.pending_help_requests.append((self.developer_id, task.task_id))
                self.waiting_for_help = True
                self.help_wait_steps = 0
                return helper_id
        
        return None
    
    def provide_help(self, requester_id: int, task_id: int) -> bool:
        """도움 제공"""
        if not self.pending_help_requests:
            return False
        
        # help_giving 성향에 따른 확률
        if self.rng.random() > self.attrs.help_giving:
            return False
        
        requester = self.model.get_developer(requester_id)
        task = self.model.backlog.get_task(task_id)
        
        if requester and task:
            # 도움 효과: 불확실성 감소
            effectiveness = self.attrs.skill_domain * self.attrs.comm_efficiency
            task.uncertainty *= (1 - effectiveness * 0.3)
            
            self.help_given_count += 1
            requester.help_received_count += 1
            requester.waiting_for_help = False
            
            # 신뢰도 증가
            self.model.network.update_trust(
                requester_id, self.developer_id, 0.05
            )
            
            return True
        
        return False
    
    def start_task(self, task: "Task") -> None:
        """태스크 시작"""
        task.start(self.developer_id, self.model.schedule.steps)
        self.current_task_id = task.task_id
        self.state = DeveloperState.WORKING
        self.tasks_in_progress += 1
    
    def work_on_task(self, task: "Task") -> bool:
        """태스크 작업 수행, 완료 시 True 반환"""
        # AI 사용 결정
        using_ai = self.should_use_ai(task)
        if using_ai:
            task.ai_used = True
            task.ai_usage_intensity += 0.1
            self.ai_usage_count += 1
        
        # 작업 진행
        velocity = self.calculate_work_velocity(task, using_ai)
        work_done = velocity
        self.total_work_done += work_done
        
        is_complete = task.progress(work_done)
        
        # 결함 발생 확률 계산
        if using_ai and self.rng.random() < 0.1:  # 10% 확률로 결함 체크
            ai_risk = self.model.config.ai_effects.bug_risk_multiplier
            verification_reduction = (
                self.attrs.verification_rigor 
                * self.model.config.ai_effects.verification_risk_reduction
            )
            adjusted_risk = ai_risk * (1 - verification_reduction)
            
            if task.introduce_bug(self.rng, adjusted_risk):
                self.bugs_introduced += 1
        
        return is_complete
    
    def complete_task(self, task: "Task") -> None:
        """태스크 완료 처리"""
        if task.review_required:
            task.submit_for_review(self.model.schedule.steps)
            self.state = DeveloperState.WAITING_REVIEW
            
            # 리뷰어 선택 및 할당
            reviewer_id = self.model.network.get_potential_reviewer(
                self.developer_id, 
                task.module,
                {d.developer_id: d.module_expertise for d in self.model.developers}
            )
            if reviewer_id:
                reviewer = self.model.get_developer(reviewer_id)
                if reviewer:
                    reviewer.pending_reviews.append(task.task_id)
                    task.reviewer_id = reviewer_id
        else:
            task.complete(self.model.schedule.steps)
            self._finalize_task(task)
    
    def _finalize_task(self, task: "Task") -> None:
        """태스크 최종화"""
        self.tasks_completed += 1
        self.tasks_in_progress -= 1
        self.previous_task_id = task.task_id
        self.previous_module = task.module
        self.current_task_id = None
        self.state = DeveloperState.IDLE
        
        # 모듈 전문성 증가
        current_expertise = self.module_expertise.get(task.module, 0.3)
        new_expertise = current_expertise + self.attrs.learning_rate * 0.05
        self.module_expertise[task.module] = min(1.0, new_expertise)
        
        # 백로그 업데이트
        self.model.backlog.mark_completed(task.task_id)
    
    def perform_review(self, task: "Task") -> bool:
        """코드 리뷰 수행, 승인 시 True"""
        return self.model.review_policy.perform_review(self, task)
    
    def detect_bug_in_review(self, task: "Task") -> bool:
        """리뷰 중 결함 탐지"""
        if not task.has_bug:
            return False
        
        # 탐지 확률: 리뷰 엄격도 + 테스트 스킬
        detection_prob = (
            self.attrs.review_strictness * 0.5 +
            self.attrs.skill_testing * 0.3 +
            self.attrs.skill_domain * 0.2
        )
        
        if task.detect_bug(detection_prob, self.rng, self.model.schedule.steps):
            self.bugs_detected += 1
            return True
        
        return False
    
    def update_fatigue(self) -> None:
        """피로도 업데이트"""
        # 작업 중이면 피로 증가
        if self.state == DeveloperState.WORKING:
            self.attrs.fatigue = min(1.0, self.attrs.fatigue + 0.01)
        # 유휴 상태면 회복
        elif self.state == DeveloperState.IDLE:
            self.attrs.fatigue = max(0.0, self.attrs.fatigue - 0.02)
    
    def update_learning(self) -> None:
        """학습 효과 적용"""
        # AI 숙련도 점진적 증가
        if self.ai_usage_count > 0:
            ai_learning = self.attrs.learning_rate * 0.001
            self.attrs.ai_proficiency = min(1.0, self.attrs.ai_proficiency + ai_learning)
    
    # =========================================================================
    # Stage 메서드들 (StagedActivation에서 호출)
    # =========================================================================
    
    def stage_task_selection(self) -> None:
        """1단계: 태스크 선택"""
        # IDLE 또는 WAITING_REVIEW 상태에서 새 태스크 선택 가능
        can_select = self.state in [DeveloperState.IDLE, DeveloperState.WAITING_REVIEW]
        if not can_select:
            return
        
        if self.current_task_id is not None:
            return
        
        # 태스크 선택 정책 적용
        task = self.model.task_selection_policy.select_task(self)
        
        if task:
            self.start_task(task)
    
    def stage_work(self) -> None:
        """2단계: 작업 수행"""
        if self.state == DeveloperState.RESOLVING_CONFLICT:
            # 충돌 해결 중
            self.conflict_resolution_remaining -= 1
            if self.conflict_resolution_remaining <= 0:
                self.state = DeveloperState.IDLE
            return
        
        if self.current_task_id is None:
            return
        
        task = self.model.backlog.get_task(self.current_task_id)
        if not task:
            return
        
        # 블로킹 체크 및 도움 요청
        if self.waiting_for_help:
            self.help_wait_steps += 1
            if self.help_wait_steps > 3:  # 3스텝 이상 대기하면 포기
                self.waiting_for_help = False
            return
        
        if self.decide_to_seek_help(task):
            self.request_help(task)
            return
        
        # 작업 진행
        is_complete = self.work_on_task(task)
        
        if is_complete:
            self.complete_task(task)
    
    def stage_interaction(self) -> None:
        """3단계: 상호작용 (질문/도움/페어링)"""
        # 도움 요청 처리
        if self.pending_help_requests:
            req = self.pending_help_requests.pop(0)
            self.provide_help(req[0], req[1])
        
        # 리뷰 처리 - IDLE 또는 WAITING_REVIEW 상태에서 가능
        can_review = self.state in [DeveloperState.IDLE, DeveloperState.WAITING_REVIEW]
        if self.pending_reviews and can_review:
            task_id = self.pending_reviews[0]
            task = self.model.backlog.get_task(task_id)
            
            if task:
                self.state = DeveloperState.REVIEWING
                self.reviewing_task_id = task_id
    
    def stage_quality(self) -> None:
        """4단계: 품질 검사 (결함 발생/탐지, 테스트)"""
        if self.reviewing_task_id is None:
            return
        
        task = self.model.backlog.get_task(self.reviewing_task_id)
        if not task:
            return
        
        # 리뷰 수행
        approved = self.perform_review(task)
        
        # 결함 탐지 시도
        bug_found = self.detect_bug_in_review(task)
        
        if bug_found or not approved:
            task.reject_review(comments=1 if bug_found else 0)
            # 원 작업자에게 리워크 알림
            if task.assigned_to is not None:
                original_dev = self.model.get_developer(task.assigned_to)
                if original_dev:
                    original_dev.current_task_id = task.task_id
                    original_dev.state = DeveloperState.WORKING
        else:
            task.approve_review(self.model.schedule.steps)
            # 원 작업자 상태 업데이트 및 태스크 최종화
            if task.assigned_to is not None:
                original_dev = self.model.get_developer(task.assigned_to)
                if original_dev:
                    original_dev._finalize_task(task)
        
        # 리뷰 완료
        self.pending_reviews.remove(self.reviewing_task_id)
        self.reviewing_task_id = None
        self.reviews_done += 1
        self.state = DeveloperState.IDLE
    
    def stage_integration(self) -> None:
        """5단계: 통합/머지"""
        # 통합 정책에서 처리
        self.model.integration_policy.process_integration(self)
    
    def stage_metrics(self) -> None:
        """6단계: 지표 수집"""
        # 피로도/학습 업데이트
        self.update_fatigue()
        self.update_learning()
    
    def step(self) -> None:
        """기본 step (StagedActivation 사용 시에는 stage 메서드들이 호출됨)"""
        pass
    
    def get_stats(self) -> Dict[str, Any]:
        """개발자 통계 반환"""
        return {
            "developer_id": self.developer_id,
            "state": self.state.value,
            "current_task_id": self.current_task_id,
            "tasks_completed": self.tasks_completed,
            "total_work_done": self.total_work_done,
            "ai_usage_count": self.ai_usage_count,
            "help_given_count": self.help_given_count,
            "help_received_count": self.help_received_count,
            "reviews_done": self.reviews_done,
            "bugs_introduced": self.bugs_introduced,
            "bugs_detected": self.bugs_detected,
            "fatigue": self.attrs.fatigue,
            **self.attrs.to_dict(),
        }

