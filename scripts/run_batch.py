#!/usr/bin/env python
"""
배치 실행 스크립트
파라미터 스윕 및 반복 실행 자동화
"""

import argparse
import itertools
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

# 프로젝트 루트를 path에 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
from rich.console import Console
from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn

from sim.config import load_config, SimulationConfig
from sim.model import ProjectModel
from sim.metrics import calculate_metrics, SimulationMetrics
from sim.io import create_output_dir, save_metrics, save_config

console = Console()


def run_single(config: SimulationConfig, run_id: str) -> SimulationMetrics:
    """단일 시뮬레이션 실행"""
    model = ProjectModel(config)
    model.run()
    return calculate_metrics(model, run_id)


def run_parameter_sweep(
    base_config_path: str,
    output_dir: str,
    param_grid: Dict[str, List[Any]],
    num_runs: int = 20,
    base_seed: int = 42,
) -> pd.DataFrame:
    """파라미터 스윕 실행"""
    
    # 파라미터 조합 생성
    keys = list(param_grid.keys())
    values = list(param_grid.values())
    combinations = list(itertools.product(*values))
    
    total_runs = len(combinations) * num_runs
    
    console.print(f"[bold]배치 실행 설정[/bold]")
    console.print(f"  파라미터: {keys}")
    console.print(f"  조합 수: {len(combinations)}")
    console.print(f"  반복 횟수: {num_runs}")
    console.print(f"  총 실행 수: {total_runs}")
    console.print()
    
    # 출력 디렉토리 생성
    batch_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    batch_dir = create_output_dir(output_dir, f"batch_{batch_id}")
    
    # 배치 설정 저장
    batch_config = {
        "base_config": base_config_path,
        "param_grid": param_grid,
        "num_runs": num_runs,
        "base_seed": base_seed,
        "total_combinations": len(combinations),
        "timestamp": datetime.now().isoformat(),
    }
    
    with open(batch_dir / "batch_config.json", "w") as f:
        json.dump(batch_config, f, indent=2)
    
    results = []
    
    with Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeRemainingColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("배치 실행 중...", total=total_runs)
        
        for combo_idx, combo in enumerate(combinations):
            combo_dir = batch_dir / f"combo_{combo_idx:04d}"
            combo_dir.mkdir(parents=True, exist_ok=True)
            
            # 파라미터 조합 정보 저장
            combo_info = dict(zip(keys, combo))
            with open(combo_dir / "params.json", "w") as f:
                json.dump(combo_info, f, indent=2)
            
            for run_idx in range(num_runs):
                # 설정 로드 및 파라미터 적용
                config = load_config(base_config_path)
                
                # 파라미터 설정
                for key, value in zip(keys, combo):
                    _set_nested_attr(config, key, value)
                
                # 시드 설정
                config.seed = base_seed + run_idx
                
                # 실행
                run_id = f"combo{combo_idx}_run{run_idx}"
                metrics = run_single(config, run_id)
                
                # 결과 수집
                result = metrics.to_dict()
                result["combo_idx"] = combo_idx
                result["run_idx"] = run_idx
                for key, value in zip(keys, combo):
                    result[f"param_{key}"] = value
                
                results.append(result)
                
                progress.update(task, advance=1)
    
    # 결과 저장
    results_df = pd.DataFrame(results)
    results_df.to_csv(batch_dir / "all_results.csv", index=False)
    
    try:
        results_df.to_parquet(batch_dir / "all_results.parquet", index=False)
    except ImportError:
        pass
    
    # 요약 통계 생성
    if keys:
        param_cols = [f"param_{k}" for k in keys]
        summary = results_df.groupby(param_cols).agg({
            "throughput": ["mean", "std", "min", "max"],
            "avg_lead_time": ["mean", "std"],
            "rework_rate": ["mean", "std"],
            "defect_rate": ["mean", "std"],
            "ai_usage_rate": ["mean", "std"],
        }).round(4)
        
        summary.to_csv(batch_dir / "summary.csv")
        
        console.print()
        console.print("[bold]요약 통계:[/bold]")
        console.print(summary.to_string())
    
    console.print()
    console.print(f"[green]결과 저장됨:[/green] {batch_dir}")
    
    return results_df


def _set_nested_attr(obj: Any, key: str, value: Any) -> None:
    """중첩 속성 설정"""
    parts = key.split(".")
    for part in parts[:-1]:
        obj = getattr(obj, part)
    setattr(obj, parts[-1], value)


def main():
    parser = argparse.ArgumentParser(description="배치 실행 스크립트")
    parser.add_argument("--config", "-c", required=True, help="기본 설정 파일")
    parser.add_argument("--output", "-o", default="batch_results", help="출력 디렉토리")
    parser.add_argument("--runs", "-r", type=int, default=20, help="반복 횟수")
    parser.add_argument("--seed", type=int, default=42, help="기본 시드")
    parser.add_argument("--param", "-p", action="append", default=[],
                        help="파라미터 스윕 (예: -p ai_effects.speed_gain=0.1,0.25,0.4)")
    
    args = parser.parse_args()
    
    # 파라미터 그리드 파싱
    param_grid = {}
    for p in args.param:
        key, values_str = p.split("=")
        values = []
        for v in values_str.split(","):
            try:
                values.append(float(v) if "." in v else int(v))
            except ValueError:
                values.append(v)
        param_grid[key] = values
    
    if not param_grid:
        console.print("[yellow]경고: 파라미터 스윕이 지정되지 않았습니다.[/yellow]")
        console.print("기본 설정으로 반복 실행합니다.")
        param_grid = {"seed": list(range(args.seed, args.seed + args.runs))}
        args.runs = 1
    
    run_parameter_sweep(
        base_config_path=args.config,
        output_dir=args.output,
        param_grid=param_grid,
        num_runs=args.runs,
        base_seed=args.seed,
    )


if __name__ == "__main__":
    main()

