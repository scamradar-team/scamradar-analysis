# -*- coding: utf-8 -*-
# Generado por el compilador de Protocol Buffers. No editar manualmente.
# Archivo fuente: cases.proto
# Versión de Protocol Buffers para Python: 5.26.1
"""Mensajes generados de Protocol Buffers."""
from google.protobuf import descriptor as _descriptor
from google.protobuf import descriptor_pool as _descriptor_pool
from google.protobuf import symbol_database as _symbol_database
from google.protobuf.internal import builder as _builder
# @@protoc_insertion_point(imports)

_sym_db = _symbol_database.Default()




DESCRIPTOR = _descriptor_pool.Default().AddSerializedFile(b'\n\x0b\x63\x61ses.proto\x12\x12scamradar.cases.v1\"f\n\x11\x43reateCaseRequest\x12\x12\n\noffer_text\x18\x01 \x01(\t\x12\x16\n\toffer_url\x18\x02 \x01(\tH\x00\x88\x01\x01\x12\x17\n\x0f\x64\x65\x63lared_seller\x18\x03 \x01(\tB\x0c\n\n_offer_url\"\x1e\n\x0b\x43\x61seRequest\x12\x0f\n\x07\x63\x61se_id\x18\x01 \x01(\t\"\xdd\x01\n\x04\x43\x61se\x12\n\n\x02id\x18\x01 \x01(\t\x12\x12\n\noffer_text\x18\x02 \x01(\t\x12\x16\n\toffer_url\x18\x03 \x01(\tH\x00\x88\x01\x01\x12\x17\n\x0f\x64\x65\x63lared_seller\x18\x04 \x01(\t\x12\x13\n\x06\x64omain\x18\x05 \x01(\tH\x01\x88\x01\x01\x12.\n\x06status\x18\x06 \x01(\x0e\x32\x1e.scamradar.cases.v1.CaseStatus\x12\x12\n\ncreated_at\x18\x07 \x01(\t\x12\x12\n\nupdated_at\x18\x08 \x01(\tB\x0c\n\n_offer_urlB\t\n\x07_domain\"M\n\x08\x45vidence\x12\n\n\x02id\x18\x01 \x01(\t\x12\x0f\n\x07rule_id\x18\x02 \x01(\t\x12\x13\n\x0b\x64\x65scription\x18\x03 \x01(\t\x12\x0f\n\x07\x65xcerpt\x18\x04 \x01(\t\"g\n\rActivatedRule\x12\n\n\x02id\x18\x01 \x01(\t\x12\x0f\n\x07version\x18\x02 \x01(\t\x12\x13\n\x0b\x64\x65scription\x18\x03 \x01(\t\x12\x0e\n\x06weight\x18\x04 \x01(\x05\x12\x14\n\x0c\x65vidence_ids\x18\x05 \x03(\t\"4\n\nThresholds\x12\x13\n\x0bmedium_from\x18\x01 \x01(\x05\x12\x11\n\thigh_from\x18\x02 \x01(\x05\"\xaf\x02\n\x08\x41nalysis\x12\n\n\x02id\x18\x01 \x01(\t\x12\x0f\n\x07\x63\x61se_id\x18\x02 \x01(\t\x12\r\n\x05score\x18\x03 \x01(\x05\x12*\n\x04\x62\x61nd\x18\x04 \x01(\x0e\x32\x1c.scamradar.cases.v1.RiskBand\x12\x15\n\rrules_version\x18\x05 \x01(\t\x12\x32\n\nthresholds\x18\x06 \x01(\x0b\x32\x1e.scamradar.cases.v1.Thresholds\x12:\n\x0f\x61\x63tivated_rules\x18\x07 \x03(\x0b\x32!.scamradar.cases.v1.ActivatedRule\x12.\n\x08\x65vidence\x18\x08 \x03(\x0b\x32\x1c.scamradar.cases.v1.Evidence\x12\x14\n\x0c\x63ompleted_at\x18\t \x01(\t\"N\n\rAnalysisReply\x12\r\n\x05\x66ound\x18\x01 \x01(\x08\x12.\n\x08\x61nalysis\x18\x02 \x01(\x0b\x32\x1c.scamradar.cases.v1.Analysis*C\n\nCaseStatus\x12\x0b\n\x07PENDING\x10\x00\x12\r\n\tANALYZING\x10\x01\x12\r\n\tCOMPLETED\x10\x02\x12\n\n\x06\x46\x41ILED\x10\x03*)\n\x08RiskBand\x12\x07\n\x03LOW\x10\x00\x12\n\n\x06MEDIUM\x10\x01\x12\x08\n\x04HIGH\x10\x02\x32\xef\x01\n\x05\x43\x61ses\x12M\n\nCreateCase\x12%.scamradar.cases.v1.CreateCaseRequest\x1a\x18.scamradar.cases.v1.Case\x12\x44\n\x07GetCase\x12\x1f.scamradar.cases.v1.CaseRequest\x1a\x18.scamradar.cases.v1.Case\x12Q\n\x0bGetAnalysis\x12\x1f.scamradar.cases.v1.CaseRequest\x1a!.scamradar.cases.v1.AnalysisReplyb\x06proto3')

_globals = globals()
_builder.BuildMessageAndEnumDescriptors(DESCRIPTOR, _globals)
_builder.BuildTopDescriptorsAndMessages(DESCRIPTOR, 'cases_pb2', _globals)
if not _descriptor._USE_C_DESCRIPTORS:
  DESCRIPTOR._loaded_options = None
  _globals['_CASESTATUS']._serialized_start=1019
  _globals['_CASESTATUS']._serialized_end=1086
  _globals['_RISKBAND']._serialized_start=1088
  _globals['_RISKBAND']._serialized_end=1129
  _globals['_CREATECASEREQUEST']._serialized_start=35
  _globals['_CREATECASEREQUEST']._serialized_end=137
  _globals['_CASEREQUEST']._serialized_start=139
  _globals['_CASEREQUEST']._serialized_end=169
  _globals['_CASE']._serialized_start=172
  _globals['_CASE']._serialized_end=393
  _globals['_EVIDENCE']._serialized_start=395
  _globals['_EVIDENCE']._serialized_end=472
  _globals['_ACTIVATEDRULE']._serialized_start=474
  _globals['_ACTIVATEDRULE']._serialized_end=577
  _globals['_THRESHOLDS']._serialized_start=579
  _globals['_THRESHOLDS']._serialized_end=631
  _globals['_ANALYSIS']._serialized_start=634
  _globals['_ANALYSIS']._serialized_end=937
  _globals['_ANALYSISREPLY']._serialized_start=939
  _globals['_ANALYSISREPLY']._serialized_end=1017
  _globals['_CASES']._serialized_start=1132
  _globals['_CASES']._serialized_end=1371
# @@protoc_insertion_point(module_scope)
