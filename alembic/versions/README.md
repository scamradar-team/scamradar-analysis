# Migraciones

Cadena: dcd0ef340141 → a813f4021c5e → b6427a1d3e90.

`b6427a1d3e90_private_case_offers.py`: upgrade() añade campos de oferta y estado,
índice de propietario y case_analyses (FK única por caso con borrado en cascada).
Copia summary a offer_text de filas anteriores, sin cambiar title/summary ni
inventar vendedor, URL o análisis. Esos casos quedan PENDING y sin resultado.
Los casos nuevos del endpoint se guardan con análisis y estado COMPLETED.

downgrade() elimina únicamente los campos y tabla nuevos; conserva los datos
anteriores. Los resultados/ofertas nuevos se perderían al revertir: realizar
respaldo antes de usar downgrade fuera del entorno descartable de pruebas.
Las pruebas comprueban actualización de filas anteriores, reversión y reaplicación.

Las migraciones inicial y USER no se modifican. Alembic usa app.config y metadata
de app.models; no se requieren cambios en bases de otros servicios.

## Consistencia de investigaciones

`7d4b2a190e63_investigation_consistency.py`: upgrade() crea el índice parcial único de trabajos
activos y la tabla investigation_retries con claves por cuenta. Antes comprueba duplicados
históricos: si existen, revierte la migración y exige resolverlos explícitamente; no modifica
ni elimina trabajos para elegir uno automáticamente. Tras resolverlos, ejecutar de nuevo
`alembic upgrade head`. downgrade() retira exclusivamente el índice y la tabla de reintentos;
al revertir se pierde el registro de esas claves. PostgreSQL aplica la migración transaccionalmente.
