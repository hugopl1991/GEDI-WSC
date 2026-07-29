#!/usr/bin/env python3
"""Run only the R pipeline inside the docker-compose service.

Usage examples (from repository root):

# Run with defaults (uses test_las and test_results.gpkg)
python scripts/run_r.py

# Specify input and output
python scripts/run_r.py --r-input path/to/las_dir --r-output out.gpkg --n-plots 20

# Pass extra options directly to the R script (quoted)
python scripts/run_r.py --r-extra "--w2w"
"""
import argparse
import subprocess
import shlex
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
SERVICE = "gedi_wsci"


def run(cmd):
    print("\nRunning:", " ".join(cmd))
    proc = subprocess.run(cmd, cwd=str(ROOT))
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)


def container_path(p: Path) -> str:
    try:
        p = p.resolve()
    except Exception:
        p = p
    try:
        rel = p.relative_to(ROOT)
        return f"/workspace/{rel.as_posix()}"
    except Exception:
        dest = ROOT / "tmp_files"
        dest.mkdir(exist_ok=True)
        target = dest / p.name
        if p.is_file():
            shutil.copy2(p, target)
        elif p.is_dir():
            shutil.rmtree(target, ignore_errors=True)
            shutil.copytree(p, target)
        return f"/workspace/tmp_files/{p.name}"


def main():
    p = argparse.ArgumentParser(description="Run only the R pipeline inside docker-compose service")
    p.add_argument("--r-input", default=None, help="R input path (dir with .las/.laz), relative to repo root")
    p.add_argument("--r-output", default=None, help="R output path (relative to repo root)")
    p.add_argument("--n-plots", default=10, type=int, help="Number of plots for R test (shorter runs use fewer plots)")
    p.add_argument("--r-extra", default=None, help="Extra raw options to append to the R command (quoted string)")
    args = p.parse_args()

    # Start docker-compose
    print("Starting docker compose (detached)...")
    run(["docker", "compose", "up", "--build", "-d"])

    # Determine host paths (use defaults if None)
    r_input_host = Path(args.r_input) if args.r_input is not None else (ROOT / 'test_las')
    r_output_host = Path(args.r_output) if args.r_output is not None else (ROOT / 'test_results.gpkg')

    # Remove existing output to avoid geopackage layer exists errors
    try:
        if r_output_host.exists():
            if r_output_host.is_file() or r_output_host.is_symlink():
                print(f"Removing existing R output file: {r_output_host}")
                r_output_host.unlink()
            elif r_output_host.is_dir():
                print(f"Removing existing R output directory: {r_output_host}")
                shutil.rmtree(r_output_host)
    except Exception as e:
        print(f"Warning: could not remove existing R output {r_output_host}: {e}")

    r_in = container_path(r_input_host)
    r_out = container_path(r_output_host)
    r_cmd = f". /opt/conda/etc/profile.d/conda.sh && conda activate gedi_wsci && Rscript als_ce_xyz_ORIGINAL.R --input {shlex.quote(r_in)} --output {shlex.quote(r_out)} --n_plots {args.n_plots}"
    if args.r_extra:
        r_cmd = r_cmd + " " + args.r_extra

    run(["docker", "compose", "exec", SERVICE, "bash", "-lc", r_cmd])

    print("\nR pipeline completed. Host output:")
    print(f" - {r_output_host}")


if __name__ == '__main__':
    main()
