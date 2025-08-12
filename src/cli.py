import json
import click
from pathlib import Path
from .services import generate_script

@click.group()
def cli():
    """Shakescript CLI"""

@cli.command()
@click.option('--scenario', required=True, type=click.Path(exists=True))
@click.option('--scene-bank', required=True, type=click.Path(exists=True))
@click.option('--days', required=True, type=int)
@click.option('--min', 'min_scenes', required=True, type=int)
@click.option('--max', 'max_scenes', required=True, type=int)
@click.option('--seed', default=1337, type=int)
@click.option('--out', required=True, type=click.Path())
def generate(scenario, scene_bank, days, min_scenes, max_scenes, seed, out):
    script = generate_script(
        scenario_path=scenario,
        scene_bank_path=scene_bank,
        num_days=days,
        min_scenes_per_day=min_scenes,
        max_scenes_per_day=max_scenes,
        seed=seed,
    )
    out_path = Path(out)
    with out_path.open('w', encoding='utf-8') as f:
        json.dump(script.dict(), f, ensure_ascii=False, indent=2)
    click.echo(f"Wrote script to {out_path}")

if __name__ == '__main__':
    cli()
