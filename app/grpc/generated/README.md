# Mensajes generados

`cases_pb2.py` y `reports_pb2.py` contienen descriptores, enums y mensajes
generados desde sus contratos. Los enlaces compactos de Reports solo incluyen
los stubs de cliente requeridos por este servicio.

Regeneración dentro de una imagen con requirements.txt instalado:

```bash
.venv/bin/python -m grpc_tools.protoc -Iprotos --python_out=app/grpc/generated \
  --grpc_python_out=app/grpc/generated protos/reports.proto
```

Los archivos de cuentas y casos no se modifican. El código generado se excluye
de cobertura; clientes y validaciones propios sí se prueban.
