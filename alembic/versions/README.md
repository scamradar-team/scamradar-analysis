# Migraciones de análisis

Cadena única, en orden:
`dcd0ef340141` → `a813f4021c5e` → `b6427a1d3e90` → `c15f0b37a9d2` →
`f02a8b7c61de` → `91be30ac5f27` → `3c6f91a2d8e4` → `7d4b2a190e63`.

Cada archivo expone `upgrade()` y `downgrade()`, sin parámetros ni retorno útil;
Alembic los invoca mediante su revisión anterior, usando la conexión configurada
en `alembic/env.py`. Las pruebas ejecutan actualización, reversión y reaplicación
en PostgreSQL descartable. Respaldar datos antes de revertir una base persistente.

| Archivo | Responsabilidad de upgrade / downgrade |
| --- | --- |
| `dcd0ef340141_initial_schema.py` | Crea cuentas y casos iniciales; la reversión elimina ese esquema. |
| `a813f4021c5e_add_user_account_role.py` | Incorpora el rol USER; la reversión convierte USER a ANALYST y restaura el conjunto anterior de roles. |
| `b6427a1d3e90_private_case_offers.py` | Añade oferta, estado, índice de propietario y análisis único por caso. Copia summary a offer_text sin inventar datos; revierte tabla y columnas nuevas. |
| `c15f0b37a9d2_mcp_analysis_jobs.py` | Crea trabajos e informes de investigación, estados y claves iniciales; la reversión elimina esos registros y estructuras. |
| `f02a8b7c61de_account_scoped_analysis_idempotency.py` | Añade hash de solicitud y unicidad de clave por cuenta; sustituye claves globales. Revertir restaura las restricciones anteriores y puede requerir resolver claves repetidas. |
| `91be30ac5f27_transactional_outbox_investigation.py` | Añade FK de caso, intentos y fallo de trabajos, además del outbox transaccional; revierte esas estructuras. |
| `3c6f91a2d8e4_outbox_retry_schedule.py` | Añade fecha e índice de próximo reintento; la reversión los elimina. |
| `7d4b2a190e63_investigation_consistency.py` | Crea índice parcial único de trabajos activos y reintentos por cuenta; rechaza duplicados históricos sin borrarlos. Revertir elimina índice y registro de claves de reintento. |

Los casos previos a ofertas privadas quedan PENDING sin resultado si carecían de
análisis. Revertir elimina datos correspondientes a las estructuras retiradas.
Estas migraciones solo acceden a la base propia de análisis; no modifican otras bases.
