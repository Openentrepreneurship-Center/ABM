"""
Command Line Interface (CLI)
Simulation execution, batch runs, result analysis
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.progress import Progress, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table

# Windows encoding fix
if sys.platform == "win32":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    
console = Console()


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Mesa-based Developer-AI Interaction ABM Simulation"""
    pass


@cli.command()
@click.option("--config", "-c", type=click.Path(exists=True),
              help="Configuration file path (YAML)")
@click.option("--output", "-o", type=click.Path(),
              default="results", help="Output directory")
@click.option("--steps", "-n", type=int, default=None,
              help="Simulation steps (overrides config)")
@click.option("--seed", "-s", type=int, default=None,
              help="Random seed (overrides config)")
@click.option("--format", "-f", type=click.Choice(["csv", "parquet", "both"]),
              default="both", help="Output format")
@click.option("--quiet", "-q", is_flag=True, help="Quiet mode")
def run(config: Optional[str], output: str, steps: Optional[int],
        seed: Optional[int], format: str, quiet: bool):
    """Run single simulation"""
    from sim.config import load_config, get_default_config
    from sim.model import ProjectModel
    from sim.metrics import calculate_metrics, generate_report
    from sim.io import (
        generate_run_id, create_output_dir, save_config,
        save_metrics, save_model_results, save_run_metadata
    )
    
    # Load config
    if config:
        sim_config = load_config(config)
    else:
        sim_config = get_default_config()
    
    # CLI option overrides
    if steps is not None:
        sim_config.num_steps = steps
    if seed is not None:
        sim_config.seed = seed
    sim_config.save_format = format
    
    # Generate Run ID
    run_id = generate_run_id(sim_config.experiment_name)
    
    if not quiet:
        console.print(f"[bold blue]Starting Simulation[/bold blue]")
        console.print(f"  Run ID: {run_id}")
        console.print(f"  Developers: {sim_config.num_developers}")
        console.print(f"  Tasks: {sim_config.num_tasks}")
        console.print(f"  Steps: {sim_config.num_steps}")
        console.print(f"  Seed: {sim_config.seed}")
        console.print()
    
    # Create and run model
    with Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
        disable=quiet
    ) as progress:
        task = progress.add_task("Running simulation...", total=3)
        
        model = ProjectModel(sim_config)
        model.run()
        progress.update(task, advance=1)
        
        metrics = calculate_metrics(model, run_id)
        progress.update(task, advance=1)
        
        output_dir = create_output_dir(output, run_id)
        
        # Save config
        save_config(sim_config, output_dir / "config.yaml")
        
        # Save results
        save_metrics(metrics, output_dir, format)
        save_model_results(model, output_dir, format)
        save_run_metadata(run_id, sim_config, metrics, output_dir)
        progress.update(task, advance=1)
    
    if not quiet:
        # Print results
        report = generate_report(metrics)
        console.print(report)
        console.print()
        console.print(f"[green]Results saved to:[/green] {output_dir}")


@cli.command()
@click.option("--config", "-c", type=click.Path(exists=True), required=True,
              help="Base configuration file path")
@click.option("--output", "-o", type=click.Path(),
              default="batch_results", help="Output directory")
@click.option("--runs", "-r", type=int, default=20,
              help="Number of repetitions")
@click.option("--param", "-p", multiple=True,
              help="Parameter sweep (e.g., -p ai_usage_rate=0.2,0.4,0.6,0.8)")
@click.option("--format", "-f", type=click.Choice(["csv", "parquet", "both"]),
              default="csv", help="Output format")
def batch(config: str, output: str, runs: int, param: tuple, format: str):
    """Batch run (parameter sweep)"""
    from sim.config import load_config
    from sim.model import ProjectModel
    from sim.metrics import calculate_metrics, aggregate_metrics
    from sim.io import (
        generate_run_id, create_output_dir, save_config,
        save_metrics, save_model_results, aggregate_batch_results,
        export_comparison_table
    )
    import itertools
    import pandas as pd
    
    base_config = load_config(config)
    
    # Parse parameter sweep
    param_grid = {}
    for p in param:
        key, values = p.split("=")
        param_grid[key] = [float(v) if "." in v else int(v) for v in values.split(",")]
    
    if param_grid:
        # Generate parameter combinations
        keys = list(param_grid.keys())
        values = list(param_grid.values())
        combinations = list(itertools.product(*values))
    else:
        combinations = [()]
        keys = []
    
    batch_id = generate_run_id("batch")
    batch_dir = create_output_dir(output, batch_id)
    
    console.print(f"[bold blue]Starting Batch Run[/bold blue]")
    console.print(f"  Batch ID: {batch_id}")
    console.print(f"  Total combinations: {len(combinations)}")
    console.print(f"  Repetitions: {runs}")
    console.print(f"  Total runs: {len(combinations) * runs}")
    console.print()
    
    all_metrics = []
    
    with Progress(console=console) as progress:
        total_runs = len(combinations) * runs
        task = progress.add_task("Running batch...", total=total_runs)
        
        for combo_idx, combo in enumerate(combinations):
            # Apply parameters
            current_config = load_config(config)  # Reload each time
            
            for key, value in zip(keys, combo):
                # Handle nested attributes
                parts = key.split(".")
                obj = current_config
                for part in parts[:-1]:
                    obj = getattr(obj, part)
                setattr(obj, parts[-1], value)
            
            for run_idx in range(runs):
                # Change seed
                current_config.seed = base_config.seed + run_idx
                
                # Run
                model = ProjectModel(current_config)
                model.run()
                
                # Calculate metrics
                run_id = f"combo{combo_idx}_run{run_idx}"
                metrics = calculate_metrics(model, run_id)
                
                # Add parameter info
                metrics_dict = metrics.to_dict()
                for key, value in zip(keys, combo):
                    metrics_dict[f"param_{key}"] = value
                metrics_dict["combo_idx"] = combo_idx
                metrics_dict["run_idx"] = run_idx
                
                all_metrics.append(metrics_dict)
                
                progress.update(task, advance=1)
    
    # Aggregate results
    results_df = pd.DataFrame(all_metrics)
    
    # Save
    if format in ["csv", "both"]:
        results_df.to_csv(batch_dir / "all_results.csv", index=False)
    if format in ["parquet", "both"]:
        try:
            results_df.to_parquet(batch_dir / "all_results.parquet", index=False)
        except ImportError:
            pass
    
    # Summary statistics
    if param_grid:
        param_cols = [f"param_{k}" for k in keys]
        summary = results_df.groupby(param_cols).agg({
            "throughput": ["mean", "std"],
            "avg_lead_time": ["mean", "std"],
            "rework_rate": ["mean", "std"],
            "defect_rate": ["mean", "std"],
            "ai_usage_rate": ["mean", "std"],
        }).round(4)
        
        summary.to_csv(batch_dir / "summary_by_params.csv")
        
        console.print()
        console.print("[bold]Summary by parameters:[/bold]")
        console.print(summary.to_string())
    
    console.print()
    console.print(f"[green]Results saved to:[/green] {batch_dir}")


@cli.command()
@click.argument("results_dir", type=click.Path(exists=True))
@click.option("--output", "-o", type=click.Path(), default=None,
              help="Output file for comparison table")
@click.option("--format", "-f", type=click.Choice(["csv", "markdown", "html"]),
              default="markdown", help="Output format")
def compare(results_dir: str, output: Optional[str], format: str):
    """Compare multiple run results"""
    from sim.io import aggregate_batch_results, export_comparison_table
    
    results_df = aggregate_batch_results(results_dir)
    
    if results_df.empty:
        console.print("[red]No results found.[/red]")
        return
    
    # Select key metrics
    key_columns = [
        "run_id", "seed", "throughput", "avg_lead_time",
        "rework_rate", "defect_rate", "ai_usage_rate"
    ]
    display_df = results_df[[c for c in key_columns if c in results_df.columns]]
    
    # Print table
    table = Table(title="Simulation Results Comparison")
    for col in display_df.columns:
        table.add_column(col)
    
    for _, row in display_df.iterrows():
        table.add_row(*[str(v) for v in row.values])
    
    console.print(table)
    
    # Save to file
    if output:
        export_comparison_table(display_df, output, format)
        console.print(f"[green]Comparison table saved to:[/green] {output}")


@cli.command()
@click.argument("run_dir", type=click.Path(exists=True))
def report(run_dir: str):
    """Print run result report"""
    from sim.io import load_run_results
    from sim.metrics import SimulationMetrics, generate_report
    
    results = load_run_results(run_dir)
    
    if "summary" not in results:
        console.print("[red]Summary data not found.[/red]")
        return
    
    # Restore SimulationMetrics
    summary = results["summary"]
    metrics = SimulationMetrics(
        run_id=summary.get("run_id", "unknown"),
        seed=summary.get("seed", 0),
        num_steps=summary.get("num_steps", 0),
        final_step=summary.get("final_step", 0),
        throughput=summary.get("throughput", 0),
        avg_lead_time=summary.get("avg_lead_time"),
        avg_cycle_time=summary.get("avg_cycle_time"),
        wip_avg=summary.get("wip_avg", 0),
        wip_max=summary.get("wip_max", 0),
        rework_rate=summary.get("rework_rate", 0),
        defect_rate=summary.get("defect_rate", 0),
        bugs_introduced=summary.get("bugs_introduced", 0),
        bugs_detected=summary.get("bugs_detected", 0),
        detection_rate=summary.get("detection_rate", 0),
        help_events=summary.get("help_events", 0),
        review_events=summary.get("review_events", 0),
        conflicts=summary.get("conflicts", 0),
        avg_collaboration_load=summary.get("avg_collaboration_load", 0),
        ai_usage_count=summary.get("ai_usage_count", 0),
        ai_usage_rate=summary.get("ai_usage_rate", 0),
        ai_induced_risk=summary.get("ai_induced_risk", 0),
        verification_cost=summary.get("verification_cost", 0),
        avg_fatigue=summary.get("avg_fatigue", 0),
        avg_ai_proficiency=summary.get("avg_ai_proficiency", 0),
        utilization_rate=summary.get("utilization_rate", 0),
    )
    
    report_text = generate_report(metrics)
    console.print(report_text)


@cli.command()
def init():
    """Initialize project (create config templates)"""
    from pathlib import Path
    import shutil
    
    # Check configs directory
    configs_dir = Path("configs")
    if not configs_dir.exists():
        configs_dir.mkdir(parents=True)
        console.print(f"[green]Created:[/green] {configs_dir}")
    
    # Copy base config file
    base_config = Path(__file__).parent.parent / "configs" / "base.yaml"
    if base_config.exists():
        target = configs_dir / "base.yaml"
        if not target.exists():
            shutil.copy(base_config, target)
            console.print(f"[green]Created:[/green] {target}")
        else:
            console.print(f"[yellow]Already exists:[/yellow] {target}")
    
    # Results directory
    results_dir = Path("results")
    if not results_dir.exists():
        results_dir.mkdir(parents=True)
        console.print(f"[green]Created:[/green] {results_dir}")
    
    console.print()
    console.print("[bold green]Initialization complete![/bold green]")
    console.print("Run simulation with:")
    console.print("  python -m sim run --config configs/base.yaml")


if __name__ == "__main__":
    cli()
