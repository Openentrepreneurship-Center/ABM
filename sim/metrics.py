"""
지표(Metrics) 시스템
KPI 계산 및 분석
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Dict, List, Optional

import numpy as np
import pandas as pd

if TYPE_CHECKING:
    from sim.model import ProjectModel


@dataclass
class SimulationMetrics:
    """시뮬레이션 지표 집합"""
    # 기본 정보
    run_id: str
    seed: int
    num_steps: int
    final_step: int
    
    # 생산성 KPI
    throughput: float = 0.0
    avg_lead_time: Optional[float] = None
    avg_cycle_time: Optional[float] = None
    wip_avg: float = 0.0
    wip_max: int = 0
    
    # 품질 KPI
    rework_rate: float = 0.0
    defect_rate: float = 0.0
    bugs_introduced: int = 0
    bugs_detected: int = 0
    detection_rate: float = 0.0
    
    # 협업 KPI
    help_events: int = 0
    review_events: int = 0
    conflicts: int = 0
    avg_collaboration_load: float = 0.0
    
    # AI 관련 KPI
    ai_usage_count: int = 0
    ai_usage_rate: float = 0.0
    ai_induced_risk: float = 0.0
    verification_cost: float = 0.0
    
    # 개발자 상태
    avg_fatigue: float = 0.0
    avg_ai_proficiency: float = 0.0
    utilization_rate: float = 0.0
    
    # 시계열 데이터 참조
    step_data: Optional[pd.DataFrame] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """딕셔너리 변환 (시계열 제외)"""
        return {
            "run_id": self.run_id,
            "seed": self.seed,
            "num_steps": self.num_steps,
            "final_step": self.final_step,
            "throughput": self.throughput,
            "avg_lead_time": self.avg_lead_time,
            "avg_cycle_time": self.avg_cycle_time,
            "wip_avg": self.wip_avg,
            "wip_max": self.wip_max,
            "rework_rate": self.rework_rate,
            "defect_rate": self.defect_rate,
            "bugs_introduced": self.bugs_introduced,
            "bugs_detected": self.bugs_detected,
            "detection_rate": self.detection_rate,
            "help_events": self.help_events,
            "review_events": self.review_events,
            "conflicts": self.conflicts,
            "avg_collaboration_load": self.avg_collaboration_load,
            "ai_usage_count": self.ai_usage_count,
            "ai_usage_rate": self.ai_usage_rate,
            "ai_induced_risk": self.ai_induced_risk,
            "verification_cost": self.verification_cost,
            "avg_fatigue": self.avg_fatigue,
            "avg_ai_proficiency": self.avg_ai_proficiency,
            "utilization_rate": self.utilization_rate,
        }


def calculate_metrics(model: "ProjectModel", run_id: str = "default") -> SimulationMetrics:
    """모델에서 지표 계산"""
    # 시계열 데이터
    step_df = model.get_model_vars_dataframe()
    
    # 기본 정보
    metrics = SimulationMetrics(
        run_id=run_id,
        seed=model.config.seed,
        num_steps=model.config.num_steps,
        final_step=model.current_step,
        step_data=step_df,
    )
    
    # 생산성 KPI
    if len(step_df) > 0:
        metrics.throughput = step_df["throughput"].iloc[-1] if "throughput" in step_df else 0.0
        metrics.wip_avg = step_df["wip"].mean() if "wip" in step_df else 0.0
        metrics.wip_max = int(step_df["wip"].max()) if "wip" in step_df else 0
    
    metrics.avg_lead_time = model.backlog.get_avg_lead_time()
    
    # 사이클 타임 계산
    cycle_times = [
        t.get_cycle_time() for t in model.backlog.tasks.values()
        if t.get_cycle_time() is not None
    ]
    metrics.avg_cycle_time = np.mean(cycle_times) if cycle_times else None
    
    # 품질 KPI
    metrics.rework_rate = model.backlog.get_rework_rate()
    metrics.defect_rate = model.backlog.get_defect_rate()
    metrics.bugs_introduced = sum(d.bugs_introduced for d in model.developers)
    metrics.bugs_detected = sum(d.bugs_detected for d in model.developers)
    
    if metrics.bugs_introduced > 0:
        metrics.detection_rate = metrics.bugs_detected / metrics.bugs_introduced
    
    # 협업 KPI
    metrics.help_events = sum(d.help_given_count for d in model.developers)
    metrics.review_events = sum(d.reviews_done for d in model.developers)
    metrics.conflicts = sum(
        1 for t in model.backlog.tasks.values() if t.conflict_occurred
    )
    
    # 평균 협업 부하 (스텝당 이벤트 수)
    if model.current_step > 0:
        metrics.avg_collaboration_load = (
            (metrics.help_events + metrics.review_events) / model.current_step
        )
    
    # AI 관련 KPI
    metrics.ai_usage_count = sum(d.ai_usage_count for d in model.developers)
    
    total_tasks = sum(d.tasks_completed for d in model.developers)
    if total_tasks > 0:
        metrics.ai_usage_rate = metrics.ai_usage_count / total_tasks
    
    # AI 유도 위험 (AI 사용 태스크의 결함 비율 vs 비사용 태스크)
    ai_tasks = [t for t in model.backlog.tasks.values() if t.ai_used]
    non_ai_tasks = [t for t in model.backlog.tasks.values() if not t.ai_used]
    
    ai_bug_rate = sum(1 for t in ai_tasks if t.has_bug) / max(1, len(ai_tasks))
    non_ai_bug_rate = sum(1 for t in non_ai_tasks if t.has_bug) / max(1, len(non_ai_tasks))
    
    if non_ai_bug_rate > 0:
        metrics.ai_induced_risk = ai_bug_rate / non_ai_bug_rate
    else:
        metrics.ai_induced_risk = 1.0 if ai_bug_rate == 0 else float('inf')
    
    # 검증 비용 (검증으로 인한 추가 시간 추정)
    verification_overhead = sum(
        d.attrs.verification_rigor * d.ai_usage_count * 0.1
        for d in model.developers
    )
    metrics.verification_cost = verification_overhead
    
    # 개발자 상태
    metrics.avg_fatigue = np.mean([d.attrs.fatigue for d in model.developers])
    metrics.avg_ai_proficiency = np.mean([d.attrs.ai_proficiency for d in model.developers])
    
    # 활용률 (작업 중인 시간 비율)
    if len(step_df) > 0 and "working_developers" in step_df and "idle_developers" in step_df:
        working = step_df["working_developers"].mean()
        total = model.config.num_developers
        metrics.utilization_rate = working / total if total > 0 else 0.0
    
    return metrics


def compare_metrics(metrics_list: List[SimulationMetrics]) -> pd.DataFrame:
    """여러 시뮬레이션 결과 비교"""
    data = [m.to_dict() for m in metrics_list]
    df = pd.DataFrame(data)
    return df


def aggregate_metrics(metrics_list: List[SimulationMetrics]) -> Dict[str, Any]:
    """여러 시뮬레이션 결과 집계"""
    if not metrics_list:
        return {}
    
    df = compare_metrics(metrics_list)
    
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    
    result = {
        "count": len(metrics_list),
        "mean": df[numeric_cols].mean().to_dict(),
        "std": df[numeric_cols].std().to_dict(),
        "min": df[numeric_cols].min().to_dict(),
        "max": df[numeric_cols].max().to_dict(),
        "median": df[numeric_cols].median().to_dict(),
    }
    
    return result


def generate_report(metrics: SimulationMetrics) -> str:
    """Generate metrics report"""
    report = []
    report.append("=" * 60)
    report.append("Simulation Results Report")
    report.append("=" * 60)
    report.append("")
    
    report.append(f"Run ID: {metrics.run_id}")
    report.append(f"Seed: {metrics.seed}")
    report.append(f"Steps: {metrics.final_step} / {metrics.num_steps}")
    report.append("")
    
    report.append("-" * 40)
    report.append("Productivity Metrics")
    report.append("-" * 40)
    report.append(f"  Throughput: {metrics.throughput:.4f}")
    report.append(f"  Avg Lead Time: {metrics.avg_lead_time:.2f}" if metrics.avg_lead_time else "  Avg Lead Time: N/A")
    report.append(f"  Avg Cycle Time: {metrics.avg_cycle_time:.2f}" if metrics.avg_cycle_time else "  Avg Cycle Time: N/A")
    report.append(f"  WIP (avg/max): {metrics.wip_avg:.2f} / {metrics.wip_max}")
    report.append(f"  Utilization Rate: {metrics.utilization_rate:.2%}")
    report.append("")
    
    report.append("-" * 40)
    report.append("Quality Metrics")
    report.append("-" * 40)
    report.append(f"  Rework Rate: {metrics.rework_rate:.2%}")
    report.append(f"  Defect Rate: {metrics.defect_rate:.2%}")
    report.append(f"  Bugs Introduced/Detected: {metrics.bugs_introduced} / {metrics.bugs_detected}")
    report.append(f"  Detection Rate: {metrics.detection_rate:.2%}")
    report.append("")
    
    report.append("-" * 40)
    report.append("Collaboration Metrics")
    report.append("-" * 40)
    report.append(f"  Help Events: {metrics.help_events}")
    report.append(f"  Review Events: {metrics.review_events}")
    report.append(f"  Conflicts: {metrics.conflicts}")
    report.append(f"  Avg Collaboration Load: {metrics.avg_collaboration_load:.2f}")
    report.append("")
    
    report.append("-" * 40)
    report.append("AI Usage Metrics")
    report.append("-" * 40)
    report.append(f"  AI Usage Count: {metrics.ai_usage_count}")
    report.append(f"  AI Usage Rate: {metrics.ai_usage_rate:.2%}")
    report.append(f"  AI Induced Risk: {metrics.ai_induced_risk:.2f}")
    report.append(f"  Verification Cost: {metrics.verification_cost:.2f}")
    report.append("")
    
    report.append("-" * 40)
    report.append("Developer State")
    report.append("-" * 40)
    report.append(f"  Avg Fatigue: {metrics.avg_fatigue:.2%}")
    report.append(f"  Avg AI Proficiency: {metrics.avg_ai_proficiency:.2%}")
    report.append("")
    
    report.append("=" * 60)
    
    return "\n".join(report)

