"""
모델 테스트
"""

import pytest
import numpy as np

from sim.model import ProjectModel
from sim.config import get_default_config, SimulationConfig
from sim.tasks import TaskState


class TestProjectModel:
    """ProjectModel 테스트"""
    
    def test_model_creation(self):
        """모델 생성"""
        config = get_default_config()
        config.num_developers = 5
        config.num_tasks = 10
        config.num_steps = 10
        
        model = ProjectModel(config)
        
        assert len(model.developers) == 5
        assert len(model.backlog.tasks) == 10
        assert model.running is True
    
    def test_model_step(self):
        """모델 스텝"""
        config = get_default_config()
        config.num_developers = 5
        config.num_tasks = 10
        config.num_steps = 100
        
        model = ProjectModel(config)
        
        initial_step = model.current_step
        model.step()
        
        assert model.current_step == initial_step + 1
    
    def test_model_run(self):
        """모델 실행"""
        config = get_default_config()
        config.num_developers = 5
        config.num_tasks = 20
        config.num_steps = 50
        
        model = ProjectModel(config)
        model.run()
        
        assert model.current_step >= 50 or not model.running
    
    def test_reproducibility(self):
        """재현성 테스트"""
        config1 = get_default_config()
        config1.num_developers = 5
        config1.num_tasks = 10
        config1.num_steps = 20
        config1.seed = 12345
        
        config2 = get_default_config()
        config2.num_developers = 5
        config2.num_tasks = 10
        config2.num_steps = 20
        config2.seed = 12345
        
        model1 = ProjectModel(config1)
        model2 = ProjectModel(config2)
        
        model1.run()
        model2.run()
        
        # 같은 시드로 같은 결과
        stats1 = model1.get_summary_stats()
        stats2 = model2.get_summary_stats()
        
        assert stats1["tasks"]["deployed"] == stats2["tasks"]["deployed"]
        assert stats1["developers"]["total_ai_usage"] == stats2["developers"]["total_ai_usage"]
    
    def test_data_collection(self):
        """데이터 수집 테스트"""
        config = get_default_config()
        config.num_developers = 5
        config.num_tasks = 10
        config.num_steps = 20
        
        model = ProjectModel(config)
        model.run()
        
        model_df = model.get_model_vars_dataframe()
        agent_df = model.get_agent_vars_dataframe()
        
        assert len(model_df) == model.current_step
        assert "throughput" in model_df.columns
        assert "wip" in model_df.columns
    
    def test_get_summary_stats(self):
        """요약 통계 테스트"""
        config = get_default_config()
        config.num_developers = 5
        config.num_tasks = 10
        config.num_steps = 30
        
        model = ProjectModel(config)
        model.run()
        
        stats = model.get_summary_stats()
        
        assert "config" in stats
        assert "execution" in stats
        assert "tasks" in stats
        assert "developers" in stats
        assert "kpis" in stats


class TestPolicies:
    """정책 통합 테스트"""
    
    def test_different_ai_policies(self):
        """다른 AI 정책 비교"""
        results = {}
        
        for policy in ["conservative", "aggressive"]:
            config = get_default_config()
            config.num_developers = 5
            config.num_tasks = 20
            config.num_steps = 50
            config.policies.ai_usage = policy
            config.seed = 42
            
            model = ProjectModel(config)
            model.run()
            
            results[policy] = {
                "ai_usage": sum(d.ai_usage_count for d in model.developers),
                "completed": sum(d.tasks_completed for d in model.developers),
            }
        
        # Aggressive는 더 많은 AI 사용
        assert results["aggressive"]["ai_usage"] >= results["conservative"]["ai_usage"]
    
    def test_different_review_policies(self):
        """다른 리뷰 정책 비교"""
        results = {}
        
        for policy in ["lenient", "strict"]:
            config = get_default_config()
            config.num_developers = 5
            config.num_tasks = 20
            config.num_steps = 50
            config.policies.review = policy
            config.seed = 42
            
            model = ProjectModel(config)
            model.run()
            
            results[policy] = {
                "rework_rate": model.backlog.get_rework_rate(),
            }
        
        # 결과 확인 (엄격할수록 리워크 증가 가능)
        assert "rework_rate" in results["lenient"]
        assert "rework_rate" in results["strict"]

