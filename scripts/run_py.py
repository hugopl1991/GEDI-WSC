#!/usr/bin/env python3
"""Executa apenas a pipeline Python dentro do serviço Docker Compose.

Exemplos (a partir da raiz do repositório):

# Executa com padrões (usa test_input.csv e test_output.csv)
python scripts/run_py.py

# Especificar entrada e saída
python scripts/run_py.py --py-input caminho/rh.csv --py-output saida.csv --pft 1

# Passar opções extras diretamente para o script Python (entre aspas)
python scripts/run_py.py --py-extra "-r 'rh.*' -x id1 id2"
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
    print("\nExecutando:", " ".join(cmd))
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
    p = argparse.ArgumentParser(description="Executa apenas a pipeline Python dentro do serviço Docker Compose")
    p.add_argument("--py-input", default=None, help="Arquivo CSV de entrada (relativo à raiz do repositório). Se omitido, usa test_input.csv")
    p.add_argument("--py-output", default=None, help="Arquivo CSV de saída (relativo à raiz do repositório)")
    p.add_argument("--pft", default=None, help="Valor PFT para o script Python (inteiro ou nome de coluna)")
    p.add_argument("--rh-cols", default=None, help="Padrão (regex) para colunas RH")
    p.add_argument("--index-cols", default=None, nargs="*", help="Colunas a copiar do input para o output (separadas por espaço)")
    p.add_argument("--py-extra", default=None, help="Opções extras passadas diretamente ao script Python (entre aspas)")
    args = p.parse_args()

    # Inicia docker-compose
    print("Iniciando Docker Compose (em segundo plano)...")
    run(["docker", "compose", "up", "--build", "-d"])

    # Determina caminhos no host (usa padrões se não informados)
    py_input_host = Path(args.py_input) if args.py_input is not None else (ROOT / 'test_input.csv')
    py_output_host = Path(args.py_output) if args.py_output is not None else (ROOT / 'test_output.csv')

    # Remove arquivo de saída existente, se houver
    try:
        if py_output_host.exists():
            print(f"Removendo arquivo de saída Python existente: {py_output_host}")
            py_output_host.unlink()
    except Exception as e:
        print(f"Aviso: não foi possível remover {py_output_host}: {e}")

    py_in = container_path(py_input_host)
    py_out = container_path(py_output_host)

    py_cmd_parts = [". /opt/conda/etc/profile.d/conda.sh", "&&", "conda activate gedi_wsci", "&&", "python gedi_wsci.py", "-i", shlex.quote(py_in), "-o", shlex.quote(py_out)]
    if args.pft is not None:
        py_cmd_parts += ["-p", str(args.pft)]
    if args.rh_cols:
        py_cmd_parts += ["-r", shlex.quote(args.rh_cols)]
    if args.index_cols:
        py_cmd_parts += ["-x"] + [shlex.quote(x) for x in args.index_cols]
    if args.py_extra:
        py_cmd_parts += [args.py_extra]
    py_cmd = " ".join(py_cmd_parts)

    print(f"Executando pipeline Python: input={py_input_host} output={py_output_host}")
    run(["docker", "compose", "exec", SERVICE, "bash", "-lc", py_cmd])

    print("\nPipeline Python concluída. Saída no host:")
    print(f" - {py_output_host}")


if __name__ == '__main__':
    main()
