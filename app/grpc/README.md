# Interfaces gRPC

El servidor comparte puerto 50051 para AccountService existente y Cases nuevo.
InternalAuthInterceptor valida x-internal-token antes de invocar métodos.

- `case_identity.py`: `read_case_identity(context)` valida una única cabecera
  x-scamradar-identity (JSON hasta 1024 caracteres), subjectId/correlationId UUID,
  role USER/ADMIN y authVersion entero 1. Retorna el sujeto o aborta UNAUTHENTICATED.
  Solo puede confiarse en ella tras autenticar al servicio emisor.
- `case_servicer.py`: `CasesServicer(session_factory)` adapta CreateCase/GetCase/
  ListCases/GetAnalysis a CaseService. `_execute(context,operation)` abre/cierra sesión y
  convierte errores sin filtrar excepciones o SQL. `case_message(case)` devuelve
  fechas UTC y conserva presencia de campos opcionales. GetAnalysis distingue
  ausencia legítima de resultado y caso ajeno/inexistente.
- `ListCases` toma identidad de metadata; page.first omitido usa 20, page.after
  se valida contra sujeto/token y responde CaseConnection con nodos y PageInfo.
- `case_bindings.py`: CasesStub(channel) construye clientes unarios usando los
  mensajes generados. `add_cases_to_server(servicer,server)` registra handlers
  con serializadores del descriptor. SERVICE y _OPERATIONS fijan rutas/tipos.
  Es código propio y se incluye en cobertura; no se presenta como archivo generado.
- `server.py`: serve() registra ahora ambos servicios sobre el mismo puerto.
- `account_servicer.py`, `interceptors.py`: servicio de cuentas y control interno
  existentes; no se alteran. Los mensajes existentes siguen en generated/analysis_*.
- `__init__.py`: identifica el paquete de transporte.

El BFF debe construir identidad desde JWT verificado, nunca desde argumentos del
navegador. Compartir la credencial interna equivale a confiar en ese llamante.
El servidor existente no ofrece TLS: desarrollo aislado; producción requiere
cifrado del transporte antes de transmitir credenciales o contenido privado.

- `investigation_servicer.py`: InvestigationJobMethods registra creación, consulta, Retry,
  Start, Complete y Fail con la identidad verificada. `_message(job, report)` serializa
  informe, intentos y fechas persistidas mediante `_timestamp(value)` en UTC. `_object(value)`
  valida objetos JSON. Los errores de dominio se traducen a estados gRPC saneados.
