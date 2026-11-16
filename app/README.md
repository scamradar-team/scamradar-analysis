# Servicio de análisis

`models/` define persistencia; `db/` crea sesiones; `analysis/` contiene el motor
existente de reglas; `cases/` coordina el alta privada y la conservación de su
resultado; `grpc/` adapta las interfaces de cuentas y casos.

El flujo nuevo es Cases gRPC → CaseService → PostgreSQL y motor de reglas.
El BFF solo consume la interfaz; no accede a tablas ni calcula puntuaciones.
Los datos de oferta son texto no confiable y nunca se ejecutan como instrucciones.
