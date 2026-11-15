# -*- coding: utf-8 -*-
# Generado por el compilador de Protocol Buffers. No editar manualmente.
# Archivo fuente: analysis.proto
# Versión del generador de Protocol Buffers para Python: 5.26.1
"""Código generado para el protocolo."""
from google.protobuf import descriptor as _descriptor
from google.protobuf import descriptor_pool as _descriptor_pool
from google.protobuf import symbol_database as _symbol_database
from google.protobuf.internal import builder as _builder
# Punto de inserción de importaciones del compilador.

_sym_db = _symbol_database.Default()




DESCRIPTOR = _descriptor_pool.Default().AddSerializedFile(b'\n\x0e\x61nalysis.proto\x12\x15scamradar.analysis.v1\"i\n\x07\x41\x63\x63ount\x12\n\n\x02id\x18\x01 \x01(\t\x12\r\n\x05\x65mail\x18\x02 \x01(\t\x12\x11\n\tfull_name\x18\x03 \x01(\t\x12\x30\n\x04role\x18\x04 \x01(\x0e\x32\".scamradar.analysis.v1.AccountRole\"E\n\x0fRegisterRequest\x12\r\n\x05\x65mail\x18\x01 \x01(\t\x12\x10\n\x08password\x18\x02 \x01(\t\x12\x11\n\tfull_name\x18\x03 \x01(\t\"6\n\x13\x41uthenticateRequest\x12\r\n\x05\x65mail\x18\x01 \x01(\t\x12\x10\n\x08password\x18\x02 \x01(\t\"\'\n\x11GetAccountRequest\x12\x12\n\naccount_id\x18\x01 \x01(\t*=\n\x0b\x41\x63\x63ountRole\x12\x08\n\x04USER\x10\x00\x12\t\n\x05\x41\x44MIN\x10\x01\x12\x0b\n\x07\x41NALYST\x10\x02\x12\x0c\n\x08REVIEWER\x10\x03\x32\x98\x02\n\x0e\x41\x63\x63ountService\x12R\n\x08Register\x12&.scamradar.analysis.v1.RegisterRequest\x1a\x1e.scamradar.analysis.v1.Account\x12Z\n\x0c\x41uthenticate\x12*.scamradar.analysis.v1.AuthenticateRequest\x1a\x1e.scamradar.analysis.v1.Account\x12V\n\nGetAccount\x12(.scamradar.analysis.v1.GetAccountRequest\x1a\x1e.scamradar.analysis.v1.Accountb\x06proto3')

_globals = globals()
_builder.BuildMessageAndEnumDescriptors(DESCRIPTOR, _globals)
_builder.BuildTopDescriptorsAndMessages(DESCRIPTOR, 'analysis_pb2', _globals)
if not _descriptor._USE_C_DESCRIPTORS:
  DESCRIPTOR._loaded_options = None
  _globals['_ACCOUNTROLE']._serialized_start=316
  _globals['_ACCOUNTROLE']._serialized_end=377
  _globals['_ACCOUNT']._serialized_start=41
  _globals['_ACCOUNT']._serialized_end=146
  _globals['_REGISTERREQUEST']._serialized_start=148
  _globals['_REGISTERREQUEST']._serialized_end=217
  _globals['_AUTHENTICATEREQUEST']._serialized_start=219
  _globals['_AUTHENTICATEREQUEST']._serialized_end=273
  _globals['_GETACCOUNTREQUEST']._serialized_start=275
  _globals['_GETACCOUNTREQUEST']._serialized_end=314
  _globals['_ACCOUNTSERVICE']._serialized_start=380
  _globals['_ACCOUNTSERVICE']._serialized_end=660
# Punto de inserción del ámbito del módulo.
