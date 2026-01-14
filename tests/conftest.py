"""
Pytest 설정 및 공통 fixture
"""

import pytest
import numpy as np
import sys
from pathlib import Path

# 프로젝트 루트를 path에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


@pytest.fixture
def rng():
    """고정 시드 랜덤 생성기"""
    return np.random.default_rng(42)


@pytest.fixture
def small_config():
    """작은 규모 테스트용 설정"""
    from sim.config import get_default_config
    
    config = get_default_config()
    config.num_developers = 5
    config.num_tasks = 10
    config.num_steps = 20
    config.seed = 42
    
    return config


@pytest.fixture
def sample_model(small_config):
    """샘플 모델"""
    from sim.model import ProjectModel
    
    return ProjectModel(small_config)


@pytest.fixture
def completed_model(small_config):
    """실행 완료된 모델"""
    from sim.model import ProjectModel
    
    model = ProjectModel(small_config)
    model.run()
    
    return model

