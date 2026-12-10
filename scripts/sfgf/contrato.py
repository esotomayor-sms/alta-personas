"""Lectura del contrato de una Feature: cláusulas EARS (`REQ-*`) y propiedades PBT (`PROP-*`).

Es la misma definición que usa el Gatekeeper (`sfgf_gatekeeper.spec`): una cláusula es una LÍNEA DE
LISTA que empieza por su ID y una propiedad es una FILA DE TABLA que empieza por su ID. Lo que no
cumpla ese formato, el Gate 2 no lo ve: un `### PROP-01` como encabezado pasa desapercibido y no se
exige ninguna propiedad. Si se cambia acá, hay que cambiarlo allá (y al revés).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

# Mismos patrones que sfgf_gatekeeper/spec.py.
REQ_DEFINICION = re.compile(r"^\s*[-*]\s+\*{0,2}`?(REQ-(?:[A-Z]+-)?\d{2}(?:\.\d+)?)`?", re.M)
PROP_DEFINICION = re.compile(r"^\|\s*\*{0,2}`?(PROP-\d{2})`?", re.M)
REQ_CUALQUIERA = re.compile(r"\bREQ-(?:[A-Z]+-)?\d{2}(?:\.\d+)?\b")
PROP_CUALQUIERA = re.compile(r"\bPROP-\d{2}\b")

_ID_AL_INICIO = re.compile(r"^\s*[-*]?\s*REQ-\S+\s*(?:\([^)]*\))?\s*:?\s*")
_PATRONES_EARS = tuple(
    re.compile(p, re.I)
    for p in (
        r"^THE\s+.+?\s+SHALL\b",
        r"^WHEN\s+.+?,?\s+THE\s+.+?\s+SHALL\b",
        r"^WHILE\s+.+?,?\s+THE\s+.+?\s+SHALL\b",
        r"^IF\s+.+?,?\s+THEN\s+THE\s+.+?\s+SHALL\b",
        r"^WHERE\s+.+?,?\s+THE\s+.+?\s+SHALL\b",
    )
)


@dataclass(frozen=True)
class Clausula:
    id: str
    linea: str


@dataclass(frozen=True)
class Propiedad:
    id: str
    fila: str

    @property
    def requisitos(self) -> list[str]:
        """IDs `REQ-*` que cita la fila, sin contar el ID de la propiedad."""
        return REQ_CUALQUIERA.findall(self.fila)


@dataclass
class Contrato:
    requirements: str = ""
    design: str = ""
    tasks: str = ""
    faltan: list[str] = field(default_factory=list)

    def clausulas(self) -> list[Clausula]:
        return [
            Clausula(m.group(1), linea)
            for linea in self.requirements.splitlines()
            if (m := REQ_DEFINICION.match(linea))
        ]

    def propiedades(self) -> list[Propiedad]:
        return [
            Propiedad(m.group(1), linea)
            for linea in self.design.splitlines()
            if (m := PROP_DEFINICION.match(linea))
        ]


def cargar(spec: Path) -> Contrato:
    """Lee los tres archivos del contrato; los que faltan quedan registrados, no lanzan."""
    contrato = Contrato()
    for nombre in ("requirements", "design", "tasks"):
        ruta = spec / f"{nombre}.md"
        try:
            setattr(contrato, nombre, ruta.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            contrato.faltan.append(f"{nombre}.md")
    return contrato


def sin_formato(linea: str) -> str:
    """Texto de una cláusula sin backticks, negritas, ID ni tipo: `WHEN …, THE … SHALL …`."""
    plano = re.sub(r"[`*]", "", linea)
    return _ID_AL_INICIO.sub("", plano).strip()


def es_ears(linea: str) -> bool:
    texto = sin_formato(linea)
    return any(patron.search(texto) for patron in _PATRONES_EARS)


def padres(ids: list[str]) -> set[str]:
    """IDs que tienen cláusulas hijas (`REQ-01` con `REQ-01.1`): lo verificable son los hijos."""
    return {i for i in ids if any(otro.startswith(i + ".") for otro in ids)}


def padres_implicitos(ids: list[str]) -> set[str]:
    """Padres deducidos de los hijos: `REQ-01.1` implica un `REQ-01`, aunque este sea un encabezado
    (`### Requisito 1 (`REQ-01`)`) y no una línea de lista. Citarlo es válido."""
    return {i.rsplit(".", 1)[0] for i in ids if "." in i}


def cubre(id_: str, mencionados: set[str]) -> bool:
    """¿Alguna mención cubre la cláusula? Mencionar a su padre (`REQ-01`) cubre a `REQ-01.1`."""
    return id_ in mencionados or id_.rsplit(".", 1)[0] in mencionados
