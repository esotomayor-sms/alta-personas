"""Perfiles de Hypothesis: `dev` (50), `ci` (200) y `gate` (500, sin deadline).

El pre-flight del Gate 2 corre con `--hypothesis-profile=gate`; el flag
`--hypothesis-max-examples` no existe.
"""

from __future__ import annotations

from hypothesis import settings

settings.register_profile("dev", max_examples=50)
settings.register_profile("ci", max_examples=200)
settings.register_profile("gate", max_examples=500, deadline=None)
settings.load_profile("dev")
