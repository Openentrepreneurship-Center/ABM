"""
지표 시스템 테스트
"""

import pytest
import numpy as np

from sim.model import ProjectModel
from sim.config import get_default_config
from sim.metrics import (
    calculate_metrics,
    SimulationMetrics,
    generate_report,
    compare_metrics,
    aggregate_metrics,
)


class TestMetricsCalculation:
    """지표 계산 테스트"""
    
    def test_calculate_metrics(self):
        """지표 계산"""
        config = get_default_config()
        config.num_developers = 5
        config.num_tasks = 20
        config.num_steps = 30
        
        model = ProjectModel(config)
        model.run()
        
        metrics = calculate_metrics(model, "test_run")
        
        assert metrics.run_id == "test_run"
        assert metrics.seed == config.seed
        assert metrics.final_step == model.current_step
        assert metrics.throughput >= 0
    
    def test_metrics_to_dict(self):
        """지표 딕셔너리 변환"""
        metrics = SimulationMetrics(
            run_id="test",
            seed=42,
            num_steps=100,
            final_step=100,
            throughput=0.5,
            rework_rate=0.1,
        )
        
        d = metrics.to_dict()
        
        assert d["run_id"] == "test"
        assert d["seed"] == 42
        assert d["throughput"] == 0.5


class TestReportGeneration:
    """보고서 생성 테스트"""
    
    def test_generate_report(self):
        """보고서 생성"""
        metrics = SimulationMetrics(
            run_id="test",
            seed=42,
            num_steps=100,
            final_step=100,
            throughput=0.5,
            avg_lead_time=15.0,
            rework_rate=0.1,
            defect_rate=0.05,
            ai_usage_rate=0.3,
            avg_fatigue=0.2,
            utilization_rate=0.8,
        )
        
        report = generate_report(metrics)
        
        assert "Simulation Results Report" in report
        assert "Throughput" in report
        assert "Rework Rate" in report


class TestMetricsComparison:
    """지표 비교 테스트"""
    
    def test_compare_metrics(self):
        """지표 비교"""
        metrics_list = [
            SimulationMetrics(run_id="run1", seed=1, num_steps=100, final_step=100, throughput=0.4),
            SimulationMetrics(run_id="run2", seed=2, num_steps=100, final_step=100, throughput=0.5),
            SimulationMetrics(run_id="run3", seed=3, num_steps=100, final_step=100, throughput=0.6),
        ]
        
        df = compare_metrics(metrics_list)
        
        assert len(df) == 3
        assert "throughput" in df.columns
    
    def test_aggregate_metrics(self):
        """지표 집계"""
        metrics_list = [
            SimulationMetrics(run_id="run1", seed=1, num_steps=100, final_step=100, throughput=0.4),
            SimulationMetrics(run_id="run2", seed=2, num_steps=100, final_step=100, throughput=0.5),
            SimulationMetrics(run_id="run3", seed=3, num_steps=100, final_step=100, throughput=0.6),
        ]
        
        agg = aggregate_metrics(metrics_list)
        
        assert agg["count"] == 3
        assert "mean" in agg
        assert "std" in agg
        assert abs(agg["mean"]["throughput"] - 0.5) < 0.01

