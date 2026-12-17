"""Definición de la tabla personas."""

from __future__ import annotations

from sqlalchemy import Column, Date, String, Table, UniqueConstraint

from alta_personas.shared.db import metadata

personas = Table(
    "personas",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("nombre", String(100), nullable=False),
    Column("apellido", String(100), nullable=False),
    Column("tipo_documento", String(9), nullable=False),
    Column("numero_documento", String(9), nullable=False),
    Column("fecha_nacimiento", Date, nullable=False),
    Column("email", String(254), nullable=True),
    UniqueConstraint("tipo_documento", "numero_documento", name="uq_personas_documento"),
)
