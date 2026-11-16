# Mensajes generados

`cases_pb2.py` contiene descriptores, enums y clases de protos/cases.proto,
generados con grpcio-tools 1.65.1. No contiene lógica de casos ni autorizaciones.
Se conserva el descriptor sin cambios; las cabeceras descriptivas se localizan
al español. La implementación de enlaces compactos está fuera de esta carpeta.

Regeneración dentro de una imagen con requirements.txt instalado:

```bash
python -m grpc_tools.protoc -Iprotos --python_out=app/grpc/generated protos/cases.proto
```

`analysis_pb2.py` y `analysis_pb2_grpc.py` pertenecen al contrato previo de cuentas
y no se modifican. `.coveragerc` excluye esta carpeta por contener código generado;
los servicios, validaciones y enlaces propios se prueban y computan normalmente.
