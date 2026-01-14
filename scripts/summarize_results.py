#!/usr/bin/env python
"""
결과 요약 스크립트
배치 실행 결과 분석 및 시각화
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

# 프로젝트 루트를 path에 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from rich.console import Console
from rich.table import Table

console = Console()


def load_batch_results(batch_dir: Path) -> pd.DataFrame:
    """배치 결과 로드"""
    # Parquet 우선 시도
    parquet_path = batch_dir / "all_results.parquet"
    if parquet_path.exists():
        return pd.read_parquet(parquet_path)
    
    # CSV 폴백
    csv_path = batch_dir / "all_results.csv"
    if csv_path.exists():
        return pd.read_csv(csv_path)
    
    raise FileNotFoundError(f"결과 파일을 찾을 수 없습니다: {batch_dir}")


def generate_summary_table(df: pd.DataFrame, param_cols: list) -> Table:
    """요약 테이블 생성"""
    table = Table(title="파라미터별 성과 요약")
    
    # 컬럼 추가
    for col in param_cols:
        table.add_column(col.replace("param_", ""), style="cyan")
    
    table.add_column("Throughput", style="green")
    table.add_column("Lead Time", style="yellow")
    table.add_column("Rework Rate", style="red")
    table.add_column("Defect Rate", style="red")
    table.add_column("AI Usage", style="magenta")
    
    # 그룹별 통계
    grouped = df.groupby(param_cols).agg({
        "throughput": "mean",
        "avg_lead_time": "mean",
        "rework_rate": "mean",
        "defect_rate": "mean",
        "ai_usage_rate": "mean",
    }).round(4)
    
    for idx, row in grouped.iterrows():
        if isinstance(idx, tuple):
            param_values = [str(v) for v in idx]
        else:
            param_values = [str(idx)]
        
        table.add_row(
            *param_values,
            f"{row['throughput']:.4f}",
            f"{row['avg_lead_time']:.2f}" if pd.notna(row['avg_lead_time']) else "N/A",
            f"{row['rework_rate']:.2%}",
            f"{row['defect_rate']:.2%}",
            f"{row['ai_usage_rate']:.2%}",
        )
    
    return table


def plot_comparison(df: pd.DataFrame, param_col: str, output_dir: Path) -> None:
    """비교 플롯 생성"""
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    
    metrics = [
        ("throughput", "Throughput", "처리량"),
        ("avg_lead_time", "Lead Time (steps)", "리드 타임"),
        ("rework_rate", "Rework Rate", "리워크 비율"),
        ("defect_rate", "Defect Rate", "결함 비율"),
    ]
    
    for ax, (metric, ylabel, title) in zip(axes.flatten(), metrics):
        sns.boxplot(data=df, x=param_col, y=metric, ax=ax)
        ax.set_title(title)
        ax.set_ylabel(ylabel)
        ax.set_xlabel(param_col.replace("param_", ""))
    
    plt.tight_layout()
    plt.savefig(output_dir / "comparison_boxplot.png", dpi=150)
    plt.close()
    
    console.print(f"[green]플롯 저장됨:[/green] {output_dir / 'comparison_boxplot.png'}")


def plot_time_series(df: pd.DataFrame, output_dir: Path) -> None:
    """시계열 플롯 (개별 run에서 step 데이터가 있는 경우)"""
    # 이 함수는 step_data가 있는 경우에만 사용
    pass


def generate_report(df: pd.DataFrame, batch_dir: Path, output_path: Path) -> None:
    """마크다운 보고서 생성"""
    param_cols = [c for c in df.columns if c.startswith("param_")]
    
    lines = []
    lines.append("# 시뮬레이션 배치 실행 결과 보고서\n")
    
    # 배치 설정 로드
    batch_config_path = batch_dir / "batch_config.json"
    if batch_config_path.exists():
        with open(batch_config_path) as f:
            batch_config = json.load(f)
        
        lines.append("## 실행 설정\n")
        lines.append(f"- 기본 설정: `{batch_config.get('base_config', 'N/A')}`")
        lines.append(f"- 총 조합 수: {batch_config.get('total_combinations', 'N/A')}")
        lines.append(f"- 반복 횟수: {batch_config.get('num_runs', 'N/A')}")
        lines.append(f"- 실행 시간: {batch_config.get('timestamp', 'N/A')}")
        lines.append("")
    
    # 파라미터 그리드
    if param_cols:
        lines.append("## 파라미터 그리드\n")
        for col in param_cols:
            values = sorted(df[col].unique())
            lines.append(f"- {col.replace('param_', '')}: {values}")
        lines.append("")
    
    # 요약 통계
    lines.append("## 주요 지표 요약\n")
    
    if param_cols:
        grouped = df.groupby(param_cols).agg({
            "throughput": ["mean", "std"],
            "avg_lead_time": ["mean", "std"],
            "rework_rate": ["mean", "std"],
            "defect_rate": ["mean", "std"],
            "ai_usage_rate": ["mean", "std"],
        }).round(4)
        
        lines.append(grouped.to_markdown())
    else:
        summary = df[["throughput", "avg_lead_time", "rework_rate", 
                      "defect_rate", "ai_usage_rate"]].describe().round(4)
        lines.append(summary.to_markdown())
    
    lines.append("")
    
    # 최고/최저 성과
    lines.append("## 주요 발견\n")
    
    best_throughput_idx = df["throughput"].idxmax()
    best_row = df.loc[best_throughput_idx]
    lines.append(f"### 최고 처리량 조합")
    for col in param_cols:
        lines.append(f"- {col.replace('param_', '')}: {best_row[col]}")
    lines.append(f"- Throughput: {best_row['throughput']:.4f}")
    lines.append("")
    
    best_quality_idx = df["defect_rate"].idxmin()
    best_quality = df.loc[best_quality_idx]
    lines.append(f"### 최저 결함률 조합")
    for col in param_cols:
        lines.append(f"- {col.replace('param_', '')}: {best_quality[col]}")
    lines.append(f"- Defect Rate: {best_quality['defect_rate']:.2%}")
    lines.append("")
    
    # 상관관계
    lines.append("## 지표 간 상관관계\n")
    corr_cols = ["throughput", "avg_lead_time", "rework_rate", 
                 "defect_rate", "ai_usage_rate"]
    corr = df[corr_cols].corr().round(3)
    lines.append(corr.to_markdown())
    lines.append("")
    
    # 저장
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    
    console.print(f"[green]보고서 저장됨:[/green] {output_path}")


def main():
    parser = argparse.ArgumentParser(description="배치 결과 요약 스크립트")
    parser.add_argument("batch_dir", type=Path, help="배치 결과 디렉토리")
    parser.add_argument("--plot", action="store_true", help="플롯 생성")
    parser.add_argument("--report", type=Path, default=None, help="보고서 출력 경로")
    
    args = parser.parse_args()
    
    # 결과 로드
    df = load_batch_results(args.batch_dir)
    console.print(f"[bold]로드된 결과: {len(df)} runs[/bold]")
    console.print()
    
    # 파라미터 컬럼 찾기
    param_cols = [c for c in df.columns if c.startswith("param_")]
    
    # 요약 테이블 출력
    if param_cols:
        table = generate_summary_table(df, param_cols)
        console.print(table)
    
    # 전체 통계
    console.print()
    console.print("[bold]전체 통계:[/bold]")
    stats = df[["throughput", "avg_lead_time", "rework_rate", 
                "defect_rate", "ai_usage_rate"]].describe()
    console.print(stats.to_string())
    
    # 플롯 생성
    if args.plot and param_cols:
        plot_comparison(df, param_cols[0], args.batch_dir)
    
    # 보고서 생성
    if args.report:
        generate_report(df, args.batch_dir, args.report)
    else:
        # 기본 위치에 저장
        default_report = args.batch_dir / "report.md"
        generate_report(df, args.batch_dir, default_report)


if __name__ == "__main__":
    main()

