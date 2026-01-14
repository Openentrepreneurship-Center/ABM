"""
입출력(I/O) 시스템
결과 저장, 로딩, 메타데이터 관리
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Union

import pandas as pd
import yaml

if TYPE_CHECKING:
    from sim.config import SimulationConfig
    from sim.metrics import SimulationMetrics
    from sim.model import ProjectModel


def generate_run_id(prefix: str = "run") -> str:
    """유니크 run ID 생성"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}"


def create_output_dir(base_dir: Union[str, Path], run_id: str) -> Path:
    """출력 디렉토리 생성"""
    output_dir = Path(base_dir) / run_id
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def save_config(config: "SimulationConfig", output_path: Union[str, Path]) -> None:
    """설정 저장"""
    output_path = Path(output_path)
    
    with open(output_path, "w", encoding="utf-8") as f:
        yaml.dump(config.model_dump(), f, default_flow_style=False, allow_unicode=True)


def save_metrics(metrics: "SimulationMetrics", output_dir: Union[str, Path],
                 save_format: str = "both") -> Dict[str, Path]:
    """지표 저장"""
    output_dir = Path(output_dir)
    saved_files = {}
    
    # 요약 지표 (JSON)
    summary_path = output_dir / "summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(metrics.to_dict(), f, indent=2, ensure_ascii=False, default=str)
    saved_files["summary"] = summary_path
    
    # 시계열 데이터
    if metrics.step_data is not None:
        if save_format in ["csv", "both"]:
            csv_path = output_dir / "step_data.csv"
            metrics.step_data.to_csv(csv_path, index=True)
            saved_files["step_csv"] = csv_path
        
        if save_format in ["parquet", "both"]:
            try:
                parquet_path = output_dir / "step_data.parquet"
                metrics.step_data.to_parquet(parquet_path, index=True)
                saved_files["step_parquet"] = parquet_path
            except ImportError:
                pass  # pyarrow not available
    
    return saved_files


def save_model_results(model: "ProjectModel", output_dir: Union[str, Path],
                       save_format: str = "both") -> Dict[str, Path]:
    """모델 결과 저장"""
    output_dir = Path(output_dir)
    saved_files = {}
    
    # 모델 변수 데이터
    model_df = model.get_model_vars_dataframe()
    if save_format in ["csv", "both"]:
        model_csv = output_dir / "model_data.csv"
        model_df.to_csv(model_csv, index=True)
        saved_files["model_csv"] = model_csv
    
    if save_format in ["parquet", "both"]:
        try:
            model_parquet = output_dir / "model_data.parquet"
            model_df.to_parquet(model_parquet, index=True)
            saved_files["model_parquet"] = model_parquet
        except ImportError:
            pass
    
    # 에이전트 변수 데이터
    agent_df = model.get_agent_vars_dataframe()
    if not agent_df.empty:
        if save_format in ["csv", "both"]:
            agent_csv = output_dir / "agent_data.csv"
            agent_df.to_csv(agent_csv, index=True)
            saved_files["agent_csv"] = agent_csv
        
        if save_format in ["parquet", "both"]:
            try:
                agent_parquet = output_dir / "agent_data.parquet"
                agent_df.to_parquet(agent_parquet, index=True)
                saved_files["agent_parquet"] = agent_parquet
            except ImportError:
                pass
    
    # 태스크 데이터
    tasks_data = [task.to_dict() for task in model.backlog.tasks.values()]
    tasks_df = pd.DataFrame(tasks_data)
    
    if save_format in ["csv", "both"]:
        tasks_csv = output_dir / "tasks_data.csv"
        tasks_df.to_csv(tasks_csv, index=False)
        saved_files["tasks_csv"] = tasks_csv
    
    if save_format in ["parquet", "both"]:
        try:
            tasks_parquet = output_dir / "tasks_data.parquet"
            tasks_df.to_parquet(tasks_parquet, index=False)
            saved_files["tasks_parquet"] = tasks_parquet
        except ImportError:
            pass
    
    # 개발자 데이터
    developers_data = [dev.get_stats() for dev in model.developers]
    developers_df = pd.DataFrame(developers_data)
    
    if save_format in ["csv", "both"]:
        devs_csv = output_dir / "developers_data.csv"
        developers_df.to_csv(devs_csv, index=False)
        saved_files["developers_csv"] = devs_csv
    
    return saved_files


def save_run_metadata(run_id: str, config: "SimulationConfig",
                      metrics: "SimulationMetrics",
                      output_dir: Union[str, Path]) -> Path:
    """실행 메타데이터 저장"""
    output_dir = Path(output_dir)
    
    metadata = {
        "run_id": run_id,
        "timestamp": datetime.now().isoformat(),
        "config": {
            "seed": config.seed,
            "num_developers": config.num_developers,
            "num_tasks": config.num_tasks,
            "num_steps": config.num_steps,
            "network_type": config.network.type,
            "ai_policy": config.policies.ai_usage,
            "task_selection_policy": config.policies.task_selection,
            "review_policy": config.policies.review,
        },
        "results": {
            "final_step": metrics.final_step,
            "throughput": metrics.throughput,
            "avg_lead_time": metrics.avg_lead_time,
            "rework_rate": metrics.rework_rate,
            "defect_rate": metrics.defect_rate,
            "ai_usage_rate": metrics.ai_usage_rate,
        }
    }
    
    metadata_path = output_dir / "metadata.json"
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False, default=str)
    
    return metadata_path


def load_run_results(run_dir: Union[str, Path]) -> Dict[str, Any]:
    """실행 결과 로드"""
    run_dir = Path(run_dir)
    results = {}
    
    # 메타데이터
    metadata_path = run_dir / "metadata.json"
    if metadata_path.exists():
        with open(metadata_path, "r", encoding="utf-8") as f:
            results["metadata"] = json.load(f)
    
    # 요약
    summary_path = run_dir / "summary.json"
    if summary_path.exists():
        with open(summary_path, "r", encoding="utf-8") as f:
            results["summary"] = json.load(f)
    
    # 시계열 데이터
    step_parquet = run_dir / "step_data.parquet"
    step_csv = run_dir / "step_data.csv"
    
    if step_parquet.exists():
        results["step_data"] = pd.read_parquet(step_parquet)
    elif step_csv.exists():
        results["step_data"] = pd.read_csv(step_csv, index_col=0)
    
    # 모델 데이터
    model_parquet = run_dir / "model_data.parquet"
    model_csv = run_dir / "model_data.csv"
    
    if model_parquet.exists():
        results["model_data"] = pd.read_parquet(model_parquet)
    elif model_csv.exists():
        results["model_data"] = pd.read_csv(model_csv, index_col=0)
    
    # 태스크 데이터
    tasks_parquet = run_dir / "tasks_data.parquet"
    tasks_csv = run_dir / "tasks_data.csv"
    
    if tasks_parquet.exists():
        results["tasks_data"] = pd.read_parquet(tasks_parquet)
    elif tasks_csv.exists():
        results["tasks_data"] = pd.read_csv(tasks_csv)
    
    return results


def aggregate_batch_results(results_dir: Union[str, Path]) -> pd.DataFrame:
    """배치 실행 결과 집계"""
    results_dir = Path(results_dir)
    
    all_summaries = []
    
    for run_dir in results_dir.iterdir():
        if not run_dir.is_dir():
            continue
        
        summary_path = run_dir / "summary.json"
        if summary_path.exists():
            with open(summary_path, "r", encoding="utf-8") as f:
                summary = json.load(f)
                summary["run_dir"] = str(run_dir.name)
                all_summaries.append(summary)
    
    if not all_summaries:
        return pd.DataFrame()
    
    return pd.DataFrame(all_summaries)


def export_comparison_table(batch_df: pd.DataFrame, 
                            output_path: Union[str, Path],
                            format: str = "csv") -> None:
    """비교표 내보내기"""
    output_path = Path(output_path)
    
    if format == "csv":
        batch_df.to_csv(output_path, index=False)
    elif format == "markdown":
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(batch_df.to_markdown(index=False))
    elif format == "latex":
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(batch_df.to_latex(index=False))
    elif format == "html":
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(batch_df.to_html(index=False))

