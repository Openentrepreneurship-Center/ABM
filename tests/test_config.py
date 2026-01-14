"""
설정 시스템 테스트
"""

import pytest
import numpy as np
from pathlib import Path

from sim.config import (
    SimulationConfig,
    DistributionConfig,
    load_config,
    save_config,
    get_default_config,
)


class TestDistributionConfig:
    """분포 설정 테스트"""
    
    def test_normal_distribution(self):
        """정규 분포 샘플링"""
        config = DistributionConfig(
            type="normal",
            params={"mean": 0.5, "std": 0.1},
            clip_min=0.0,
            clip_max=1.0
        )
        rng = np.random.default_rng(42)
        
        samples = config.sample(rng, size=100)
        
        assert len(samples) == 100
        assert all(0 <= s <= 1 for s in samples)
        assert 0.4 < np.mean(samples) < 0.6
    
    def test_beta_distribution(self):
        """베타 분포 샘플링"""
        config = DistributionConfig(
            type="beta",
            params={"a": 2, "b": 2}
        )
        rng = np.random.default_rng(42)
        
        samples = config.sample(rng, size=100)
        
        assert len(samples) == 100
        assert all(0 <= s <= 1 for s in samples)
    
    def test_constant_distribution(self):
        """상수 분포"""
        config = DistributionConfig(
            type="constant",
            params={"value": 0.5}
        )
        rng = np.random.default_rng(42)
        
        samples = config.sample(rng, size=10)
        
        assert all(s == 0.5 for s in samples)
    
    def test_categorical_distribution(self):
        """카테고리 분포"""
        config = DistributionConfig(
            type="categorical",
            params={
                "categories": [1, 2, 3],
                "weights": [0.5, 0.3, 0.2]
            }
        )
        rng = np.random.default_rng(42)
        
        samples = config.sample(rng, size=100)
        
        assert all(s in [1, 2, 3] for s in samples)


class TestSimulationConfig:
    """시뮬레이션 설정 테스트"""
    
    def test_default_config(self):
        """기본 설정 로드"""
        config = get_default_config()
        
        assert config.num_steps == 300
        assert config.seed == 42
        assert config.num_developers == 30
        assert config.num_tasks == 200
    
    def test_config_validation(self):
        """설정 검증"""
        config = SimulationConfig(
            num_steps=100,
            num_developers=10,
            num_tasks=50
        )
        
        assert config.num_steps == 100
        assert config.num_developers == 10


class TestConfigIO:
    """설정 입출력 테스트"""
    
    def test_save_and_load_config(self, tmp_path):
        """설정 저장 및 로드"""
        config = get_default_config()
        config.num_steps = 500
        config.experiment_name = "test_exp"
        
        config_path = tmp_path / "test_config.yaml"
        save_config(config, config_path)
        
        loaded = load_config(config_path)
        
        assert loaded.num_steps == 500
        assert loaded.experiment_name == "test_exp"
    
    def test_load_base_config(self):
        """base.yaml 로드"""
        base_path = Path(__file__).parent.parent / "configs" / "base.yaml"
        
        if base_path.exists():
            config = load_config(base_path)
            assert config.num_developers == 30

