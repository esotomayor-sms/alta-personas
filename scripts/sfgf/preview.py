"""Preview de una Feature: la app corriendo en esta máquina, con datos ficticios.

Un solo comando para probar la Feature mientras se construye y para la sesión del Gate 3. Lo que
hace lo declara el producto en `[tool.sfgf.preview]` (`scripts/sfgf/config.py`):

    uv run python -m scripts.sfgf.preview                       # perfil por defecto (ligero)
    uv run python -m scripts.sfgf.preview --perfil completo     # docker compose del producto
    uv run python -m scripts.sfgf.preview --gate3 --feature FEAT-XXX   # sesión del Gate 3
    uv run python -m scripts.sfgf.preview --comprobar           # arranca, verifica la salud y sale

Perfiles:
- `ligero`: `comando` en un proceso hijo, con una base temporal (`{base}` en `entorno`). Sin
  Docker; arranca en segundos.
- `completo`: `docker compose` con el `compose.yaml` del producto (la base de datos que declara su
  `tech.md`). Se baja con sus volúmenes al terminar.

`--gate3` se niega a arrancar si la Feature no está en `CLIENT_SHOWCASE`, si el árbol tiene cambios
o si el código difiere del commit evaluado por el Gate 2 en algo que no sea un archivo de resultado.
Imprime el commit evaluado y el `HEAD` que levantó: son la «Versión mostrada» del recibo UAT.

Escucha solo en 127.0.0.1. `--exponer` escucha en todas las interfaces y avisa que la preview no
trae autenticación. Salida: 0 = OK, 1 = no arrancó o no cumple, 2 = error de uso.
"""

from __future__ import annotations

import argparse
import os
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from .config import PERFILES, ConfigError, ConfigPreview, importar_objeto, preview_config
from .gate2_registro import RegistroError, commit_actual, validar_reporte_gate2_aprobado
from .helpers import find_spec, load_yaml, repo_root

_ESPERA_SALUD = 60.0
# Código, tests y evidencia: un archivo sin seguimiento ahí podría correr en la sesión.
_SIN_SEGUIMIENTO_PROHIBIDO = ("src/", "tests/", "scripts/", "Dockerfile", "compose.yaml")


class PreviewError(Exception):
    """La preview no se puede levantar o no cumple lo que se le pide."""


@dataclass(frozen=True)
class Gate3:
    feature: str
    evaluado: str
    head: str


@dataclass(frozen=True)
class Preview:
    url: str
    perfil: str
    base: Path | None
    log: Path
    commit: str


def puerto_libre(host: str = "127.0.0.1") -> int:
    with socket.socket() as s:
        s.bind((host, 0))
        return int(s.getsockname()[1])


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=repo_root(), capture_output=True, text=True, check=False
    )


def verificar_gate3(feature: str) -> Gate3:
    """Lo que se va a mostrar es lo que evaluó el Gate 2. Falla cerrado."""
    spec = find_spec(feature)
    if spec is None:
        raise PreviewError(f"no existe la spec de {feature}")
    lifecycle = load_yaml(spec / "feature-meta.yaml").get("lifecycle") or {}
    if lifecycle.get("status") != "CLIENT_SHOWCASE":
        raise PreviewError(
            f"{feature} está en {lifecycle.get('status')}: "
            "la sesión del Gate 3 es en CLIENT_SHOWCASE"
        )
    cambios = _git("status", "--porcelain", "--untracked-files=no")
    if cambios.returncode != 0 or cambios.stdout.strip():
        raise PreviewError("el árbol tiene cambios sin commitear: la preview no sería lo evaluado")
    sueltos = _git("ls-files", "--others", "--exclude-standard")
    prohibidos = [
        r for r in sueltos.stdout.splitlines() if r.startswith(_SIN_SEGUIMIENTO_PROHIBIDO)
    ]
    if prohibidos:
        raise PreviewError(
            "hay archivos sin seguimiento en código o tests: " + ", ".join(prohibidos[:5])
        )
    try:
        validar_reporte_gate2_aprobado(spec, lifecycle, feature)
    except RegistroError as exc:
        raise PreviewError(f"el código no es el evaluado por el Gate 2: {exc}") from None
    evaluado = str((lifecycle.get("gate_2_antigravity_validation") or {})["last_evaluated_commit"])
    return Gate3(feature=feature, evaluado=evaluado, head=commit_actual())


def esperar_salud(
    url: str, *, proceso: subprocess.Popen[bytes] | None = None, limite: float = _ESPERA_SALUD
) -> None:
    fin = time.monotonic() + limite
    ultimo = ""
    while time.monotonic() < fin:
        if proceso is not None and proceso.poll() is not None:
            raise PreviewError(f"la app terminó al arrancar (código {proceso.returncode})")
        try:
            with urllib.request.urlopen(url, timeout=2) as respuesta:  # noqa: S310 (solo http local)
                if respuesta.status == 200:
                    return
                ultimo = f"respondió {respuesta.status}"
        except urllib.error.HTTPError as exc:
            ultimo = f"respondió {exc.code}"
        except (urllib.error.URLError, OSError) as exc:
            ultimo = str(exc)
        time.sleep(0.2)
    raise PreviewError(f"{url} no respondió 200 en {limite:.0f} s ({ultimo})")


def _cola(log: Path, lineas: int = 15) -> str:
    try:
        return "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-lineas:])
    except OSError:
        return ""


@contextmanager
def levantar(
    perfil: str | None = None,
    *,
    host: str = "127.0.0.1",
    puerto: int = 0,
    commit: str = "",
    cfg: ConfigPreview | None = None,
) -> Iterator[Preview]:
    """Levanta la preview, espera a que `salud` responda 200 y la baja al salir."""
    cfg = cfg or preview_config()
    perfil = perfil or cfg.perfil_por_defecto
    if perfil not in PERFILES:
        raise PreviewError(f"perfil desconocido {perfil!r}: {', '.join(PERFILES)}")
    puerto = puerto or puerto_libre("127.0.0.1")
    directorio = Path(tempfile.mkdtemp(prefix="sfgf-preview-"))
    log = directorio / "preview.log"
    url = f"http://127.0.0.1:{puerto}"
    commit = commit or commit_actual()
    try:
        if perfil == "ligero":
            with _ligero(cfg, host, puerto, directorio, log, commit) as base:
                yield Preview(url=url, perfil=perfil, base=base, log=log, commit=commit)
        else:
            with _completo(cfg, host, puerto, log, commit, url):
                yield Preview(url=url, perfil=perfil, base=None, log=log, commit=commit)
    finally:
        if not log.is_file() or not os.environ.get("SFGF_PREVIEW_CONSERVAR"):
            shutil.rmtree(directorio, ignore_errors=True)


@contextmanager
def _ligero(
    cfg: ConfigPreview, host: str, puerto: int, directorio: Path, log: Path, commit: str
) -> Iterator[Path]:
    base = directorio / "preview.db"
    entorno = {
        **os.environ,
        **{k: v.format(base=base) for k, v in cfg.entorno.items()},
        "SFGF_COMMIT": commit,
    }
    comando = shlex.split(cfg.comando.format(host=host, puerto=puerto))
    with log.open("wb") as salida:
        try:
            proceso = subprocess.Popen(  # noqa: S603 (comando del pyproject del producto)
                comando, cwd=repo_root(), env=entorno, stdout=salida, stderr=subprocess.STDOUT
            )
        except OSError as exc:
            raise PreviewError(f"no se pudo ejecutar {comando[0]!r}: {exc.strerror}") from None
        try:
            try:
                esperar_salud(f"http://127.0.0.1:{puerto}{cfg.salud}", proceso=proceso)
            except PreviewError as exc:
                salida.flush()
                raise PreviewError(f"{exc}\n{_cola(log)}") from None
            yield base
        finally:
            proceso.terminate()
            try:
                proceso.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proceso.kill()
                proceso.wait(timeout=10)


@contextmanager
def _completo(
    cfg: ConfigPreview, host: str, puerto: int, log: Path, commit: str, url: str
) -> Iterator[None]:
    if not cfg.compose:
        raise PreviewError("el perfil completo exige [tool.sfgf.preview] compose")
    compose = repo_root() / cfg.compose
    if not compose.is_file():
        raise PreviewError(
            f"no existe {cfg.compose}: el perfil completo usa el compose del producto"
        )
    if shutil.which("docker") is None:
        raise PreviewError("el perfil completo necesita Docker (docker compose)")
    proyecto = f"sfgf-preview-{puerto}"
    base = ["docker", "compose", "-f", str(compose), "-p", proyecto]
    entorno = {
        **os.environ,
        "PREVIEW_PUERTO": str(puerto),
        "PREVIEW_HOST": "0.0.0.0" if host != "127.0.0.1" else "127.0.0.1",  # noqa: S104
        "SFGF_COMMIT": commit,
    }
    arriba = subprocess.run(  # noqa: S603
        [*base, "up", "-d", "--build", "--wait"],
        cwd=repo_root(),
        env=entorno,
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        if arriba.returncode != 0:
            raise PreviewError(f"docker compose up falló:\n{arriba.stderr.strip()[-1500:]}")
        esperar_salud(f"{url}{cfg.salud}")
        yield
    finally:
        registros = subprocess.run(  # noqa: S603
            [*base, "logs", "--no-color"],
            cwd=repo_root(),
            env=entorno,
            capture_output=True,
            text=True,
            check=False,
        )
        log.write_text(registros.stdout, encoding="utf-8")
        subprocess.run(  # noqa: S603
            [*base, "down", "-v", "--remove-orphans"],
            cwd=repo_root(),
            env=entorno,
            capture_output=True,
            check=False,
        )


def cargar_semilla(cfg: ConfigPreview, url: str) -> bool:
    """Llama a la semilla del producto (`modulo:funcion(url)`). Devuelve si había una."""
    if not cfg.semilla:
        return False
    sys.path.insert(0, str(repo_root()))
    funcion = importar_objeto(cfg.semilla)
    funcion(url)
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--perfil", choices=PERFILES)
    parser.add_argument("--feature", help="FEAT-XXX (obligatoria con --gate3)")
    parser.add_argument("--gate3", action="store_true", help="sesión del Gate 3: exige lo evaluado")
    parser.add_argument("--puerto", type=int, default=0)
    parser.add_argument("--exponer", action="store_true", help="escuchar en todas las interfaces")
    parser.add_argument("--semilla", action="store_true", help="cargar los datos ficticios")
    parser.add_argument("--comprobar", action="store_true", help="arrancar, verificar y salir")
    args = parser.parse_args(argv)
    if args.gate3 and not args.feature:
        print("error: --gate3 exige --feature FEAT-XXX", file=sys.stderr)
        return 2
    try:
        cfg = preview_config()
        gate3 = verificar_gate3(args.feature) if args.gate3 else None
    except (ConfigError, PreviewError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    host = "0.0.0.0" if args.exponer else "127.0.0.1"  # noqa: S104
    if args.exponer:
        print(
            "AVISO: la preview escucha en todas las interfaces y no trae autenticación. "
            "Datos ficticios únicamente.",
            file=sys.stderr,
        )
    try:
        with levantar(
            args.perfil,
            host=host,
            puerto=args.puerto,
            commit=gate3.evaluado if gate3 else "",
            cfg=cfg,
        ) as preview:
            semilla = cargar_semilla(cfg, preview.url) if args.semilla else False
            print(f"Preview {preview.perfil} en {preview.url} · log {preview.log}")
            if preview.base is not None:
                print(f"Base temporal: {preview.base}")
            if gate3:
                print(
                    f"Gate 3 de {gate3.feature} · Commit evaluado: {gate3.evaluado} · "
                    f"HEAD mostrado: {gate3.head} · Perfil: {preview.perfil}"
                )
            if semilla:
                print("Semilla cargada (datos ficticios).")
            if args.comprobar:
                print("Salud OK.")
                return 0
            print("Ctrl+C para terminar.")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print()
    except (ConfigError, PreviewError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
