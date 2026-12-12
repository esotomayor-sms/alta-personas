"""Configuración de la aplicación."""

from __future__ import annotations

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de la aplicación desde variables de entorno."""

    model_config = SettingsConfigDict(
        env_prefix="AP_",
        env_file=None,
        extra="forbid",
        hide_input_in_errors=True,
    )

    database_url: SecretStr = SecretStr("sqlite:///./alta_personas.db")

    @classmethod
    def desde_entorno(cls) -> Settings:
        """Crea la configuración desde las variables de entorno."""
        return cls()


class ConfiguracionInvalida(Exception):
    """Error de configuración inválida."""

    def __init__(self, mensaje: str) -> None:
        super().__init__(mensaje)
        self.mensaje = mensaje
