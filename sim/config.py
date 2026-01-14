"""
설정(Configuration) 시스템
YAML 기반 설정 로딩 및 검증
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Union

import yaml
import numpy as np
from pydantic import BaseModel, Field, field_validator


class DistributionConfig(BaseModel):
    """확률 분포 설정"""
    type: Literal["normal", "beta", "triangular", "uniform", "categorical", "constant"]
    params: Dict[str, Any] = Field(default_factory=dict)
    clip_min: Optional[float] = None
    clip_max: Optional[float] = None
    
    def sample(self, rng: np.random.Generator, size: int = 1) -> np.ndarray:
        """분포에서 샘플링"""
        if self.type == "normal":
            mean = self.params.get("mean", 0.5)
            std = self.params.get("std", 0.1)
            values = rng.normal(mean, std, size)
        elif self.type == "beta":
            a = self.params.get("a", 2)
            b = self.params.get("b", 2)
            values = rng.beta(a, b, size)
        elif self.type == "triangular":
            left = self.params.get("left", 0)
            mode = self.params.get("mode", 0.5)
            right = self.params.get("right", 1)
            values = rng.triangular(left, mode, right, size)
        elif self.type == "uniform":
            low = self.params.get("low", 0)
            high = self.params.get("high", 1)
            values = rng.uniform(low, high, size)
        elif self.type == "categorical":
            categories = self.params.get("categories", [1])
            weights = self.params.get("weights", None)
            if weights:
                weights = np.array(weights) / sum(weights)
            values = rng.choice(categories, size=size, p=weights)
        elif self.type == "constant":
            value = self.params.get("value", 0.5)
            values = np.full(size, value)
        else:
            raise ValueError(f"Unknown distribution type: {self.type}")
        
        # Clipping
        if self.clip_min is not None:
            values = np.maximum(values, self.clip_min)
        if self.clip_max is not None:
            values = np.minimum(values, self.clip_max)
        
        return values if size > 1 else values[0]


class DeveloperAttributesConfig(BaseModel):
    """개발자 속성 분포 설정"""
    # 역량/도메인
    skill_general: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="normal", params={"mean": 0.60, "std": 0.12}, clip_min=0, clip_max=1
        )
    )
    skill_domain: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="normal", params={"mean": 0.55, "std": 0.15}, clip_min=0, clip_max=1
        )
    )
    skill_testing: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="normal", params={"mean": 0.50, "std": 0.15}, clip_min=0, clip_max=1
        )
    )
    experience_years: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="uniform", params={"low": 0, "high": 10}
        )
    )
    
    # 커뮤니케이션/협업
    comm_efficiency: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="normal", params={"mean": 0.55, "std": 0.15}, clip_min=0, clip_max=1
        )
    )
    help_seeking: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="beta", params={"a": 2, "b": 2}
        )
    )
    help_giving: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="beta", params={"a": 2, "b": 2}
        )
    )
    review_strictness: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="normal", params={"mean": 0.55, "std": 0.15}, clip_min=0, clip_max=1
        )
    )
    pairing_tendency: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="beta", params={"a": 2, "b": 3}
        )
    )
    
    # AI 사용 관련
    ai_usage_rate: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="beta", params={"a": 2, "b": 2}
        )
    )
    ai_proficiency: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="normal", params={"mean": 0.50, "std": 0.18}, clip_min=0, clip_max=1
        )
    )
    verification_rigor: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="beta", params={"a": 2, "b": 3}
        )
    )
    prompt_quality: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="normal", params={"mean": 0.50, "std": 0.15}, clip_min=0, clip_max=1
        )
    )
    ai_risk_tolerance: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="beta", params={"a": 2, "b": 3}
        )
    )
    
    # 작업 방식/인지
    context_switch_cost: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="beta", params={"a": 2, "b": 4}
        )
    )
    fatigue_initial: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="constant", params={"value": 0.1}
        )
    )
    learning_rate: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="beta", params={"a": 2, "b": 6}
        )
    )


class TaskAttributesConfig(BaseModel):
    """태스크 속성 분포 설정"""
    complexity: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="triangular", params={"left": 1, "mode": 4, "right": 10}
        )
    )
    uncertainty: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="beta", params={"a": 2, "b": 4}
        )
    )
    bug_base_prob: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="constant", params={"value": 0.08}
        )
    )
    rework_multiplier: DistributionConfig = Field(
        default_factory=lambda: DistributionConfig(
            type="categorical",
            params={"categories": [1, 2, 3, 4], "weights": [0.5, 0.3, 0.15, 0.05]}
        )
    )
    review_required_prob: float = 0.70
    test_required_prob: float = 0.60
    num_modules: int = 8


class DependencyConfig(BaseModel):
    """의존성 설정"""
    avg_dependencies: float = 1.2
    max_depth: int = 6
    generation_algorithm: Literal["level_based", "random_dag"] = "level_based"


class NetworkConfig(BaseModel):
    """네트워크 설정"""
    type: Literal["erdos_renyi", "watts_strogatz", "barabasi_albert", "org_hierarchy"] = "watts_strogatz"
    
    # Erdos-Renyi parameters
    er_p: float = 0.3
    
    # Watts-Strogatz parameters
    ws_k: int = 6
    ws_beta: float = 0.2
    
    # Barabasi-Albert parameters
    ba_m: int = 3
    
    # Org hierarchy parameters
    org_teams: int = 5
    org_team_size: int = 6
    org_inter_team_prob: float = 0.1
    
    # Edge attributes
    trust_weight_mean: float = 0.5
    trust_weight_std: float = 0.15
    latency_mean: float = 0.3
    latency_std: float = 0.1


class AIEffectsConfig(BaseModel):
    """AI 효과 설정"""
    speed_gain: float = 0.25  # 최대 25% 속도 증가
    bug_risk_multiplier: float = 1.20  # 결함 리스크 20% 증가
    verification_speed_penalty: float = 0.15  # 검증으로 인한 최대 15% 속도 감소
    verification_risk_reduction: float = 0.20  # 검증으로 인한 리스크 감소


class CollaborationConfig(BaseModel):
    """협업 비용 설정"""
    review_time_mean: float = 1.5
    review_time_std: float = 0.5
    help_response_delay_mean: float = 1.0
    help_response_delay_std: float = 0.3
    conflict_base_prob: float = 0.1
    conflict_resolution_cost_mean: float = 2.0
    conflict_resolution_cost_std: float = 0.5


class PolicyConfig(BaseModel):
    """정책 설정"""
    task_selection: Literal["pull_based", "manager_assign"] = "pull_based"
    ai_usage: Literal["conservative", "aggressive", "adaptive"] = "adaptive"
    review: Literal["standard", "strict", "lenient"] = "standard"
    help: Literal["network_based", "random", "skill_based"] = "network_based"
    integration: Literal["standard", "strict"] = "standard"


class SimulationConfig(BaseModel):
    """전체 시뮬레이션 설정"""
    # 기본 파라미터
    num_steps: int = 300
    seed: int = 42
    num_developers: int = 30
    num_tasks: int = 200
    
    # 하위 설정
    developer_attributes: DeveloperAttributesConfig = Field(default_factory=DeveloperAttributesConfig)
    task_attributes: TaskAttributesConfig = Field(default_factory=TaskAttributesConfig)
    dependency: DependencyConfig = Field(default_factory=DependencyConfig)
    network: NetworkConfig = Field(default_factory=NetworkConfig)
    ai_effects: AIEffectsConfig = Field(default_factory=AIEffectsConfig)
    collaboration: CollaborationConfig = Field(default_factory=CollaborationConfig)
    policies: PolicyConfig = Field(default_factory=PolicyConfig)
    
    # 출력 설정
    output_dir: str = "results"
    save_step_data: bool = True
    save_format: Literal["csv", "parquet", "both"] = "both"
    
    # 실험 메타데이터
    experiment_name: str = "default"
    run_id: Optional[str] = None


def load_config(config_path: Union[str, Path]) -> SimulationConfig:
    """YAML 파일에서 설정 로드"""
    config_path = Path(config_path)
    
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, "r", encoding="utf-8") as f:
        raw_config = yaml.safe_load(f)
    
    return SimulationConfig(**raw_config)


def save_config(config: SimulationConfig, output_path: Union[str, Path]) -> None:
    """설정을 YAML 파일로 저장"""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, "w", encoding="utf-8") as f:
        yaml.dump(config.model_dump(), f, default_flow_style=False, allow_unicode=True)


def merge_configs(base_config: Dict, override_config: Dict) -> Dict:
    """두 설정을 병합 (override가 우선)"""
    result = base_config.copy()
    
    for key, value in override_config.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_configs(result[key], value)
        else:
            result[key] = value
    
    return result


def get_default_config() -> SimulationConfig:
    """기본 설정 반환"""
    return SimulationConfig()

