# Modelo de Datos (DER)

> Generado por `gen_der.py` desde los modelos SQLAlchemy. No editar a mano.

```mermaid
erDiagram
    personas {
        VARCHAR(36) id PK
        VARCHAR(100) nombre
        VARCHAR(100) apellido
        VARCHAR(9) tipo_documento
        VARCHAR(9) numero_documento
        DATE fecha_nacimiento
        VARCHAR(254) email
    }
```
