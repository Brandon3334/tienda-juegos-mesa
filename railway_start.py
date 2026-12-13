import os
import shutil
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
SEED_MARKER = ".railway-initial-data-copied"


def initialize_persistent_data(project_root, data_dir):
    data_dir = Path(data_dir).expanduser()
    if not data_dir.is_absolute():
        raise RuntimeError("El volumen persistente debe usar una ruta absoluta.")
    data_dir = data_dir.resolve()
    project_root = Path(project_root).resolve()
    if not data_dir.is_dir() or not os.access(data_dir, os.W_OK):
        raise RuntimeError(
            "DJANGO_DATA_DIR no existe o no es escribible; verifica el volumen /data."
        )
    if (
        data_dir == project_root
        or project_root in data_dir.parents
        or data_dir in project_root.parents
    ):
        raise RuntimeError(
            "El volumen persistente debe estar fuera del directorio del proyecto."
        )

    database_path = data_dir / "db.sqlite3"
    marker_path = data_dir / SEED_MARKER
    if marker_path.exists():
        if not database_path.is_file():
            raise RuntimeError(
                "Falta db.sqlite3 en un volumen ya inicializado; no se copiará "
                "la base de datos de Git sobre el volumen."
            )
        return

    if not database_path.exists():
        shutil.copy2(project_root / "db.sqlite3", database_path)

    source_media = project_root / "media"
    target_media = data_dir / "media"
    target_media.mkdir(parents=True, exist_ok=True)
    for source_file in source_media.rglob("*"):
        if not source_file.is_file():
            continue
        target_file = target_media / source_file.relative_to(source_media)
        target_file.parent.mkdir(parents=True, exist_ok=True)
        if not target_file.exists():
            shutil.copy2(source_file, target_file)

    marker_path.write_text("Initial repository data copied once.\n", encoding="ascii")


def main():
    data_dir_value = os.environ.get("DJANGO_DATA_DIR", "").strip()
    if not data_dir_value:
        raise RuntimeError("Configura DJANGO_DATA_DIR con la ruta del volumen.")

    data_dir = Path(data_dir_value).expanduser()
    if not data_dir.is_absolute():
        raise RuntimeError("DJANGO_DATA_DIR debe ser una ruta absoluta.")
    data_dir = data_dir.resolve()
    initialize_persistent_data(PROJECT_ROOT, data_dir)

    manage_py = PROJECT_ROOT / "manage.py"
    subprocess.run(
        [sys.executable, str(manage_py), "migrate", "--noinput"],
        cwd=PROJECT_ROOT,
        check=True,
    )
    subprocess.run(
        [sys.executable, str(manage_py), "collectstatic", "--noinput"],
        cwd=PROJECT_ROOT,
        check=True,
    )

    port = os.environ.get("PORT", "").strip()
    if not port.isdecimal() or not 1 <= int(port) <= 65535:
        raise RuntimeError("PORT debe ser el puerto asignado por Railway.")

    os.execv(
        sys.executable,
        [
            sys.executable,
            "-m",
            "gunicorn",
            "--bind",
            f"0.0.0.0:{port}",
            "--workers",
            "1",
            "--access-logfile",
            "-",
            "--error-logfile",
            "-",
            "tienda_juegos.wsgi:application",
        ],
    )


if __name__ == "__main__":
    main()
