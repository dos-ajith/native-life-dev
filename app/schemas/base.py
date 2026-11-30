from datetime import datetime
from typing import Any, cast

from pydantic import (
    BaseModel,
    ConfigDict,
    GetJsonSchemaHandler,
    SerializerFunctionWrapHandler,
    model_serializer,
)
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema

from app.core.formatting_context import get_datetime_formats
from app.utils.datetime_format import format_datetime

ISO_DATETIME_FORMAT = "date-time"
SERIALIZER_SCHEMA_KEY = "serialization"


def _drop_iso_datetime_format(property_schema: dict[str, Any]) -> None:
    if property_schema.get("format") == ISO_DATETIME_FORMAT:
        del property_schema["format"]
    for variant in property_schema.get("anyOf", []):
        _drop_iso_datetime_format(variant)


class BaseReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    @model_serializer(mode="wrap")
    def _serialize_datetime_fields(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        data: dict[str, Any] = handler(self)
        date_format, time_format = get_datetime_formats()
        for field_name in data:
            value = getattr(self, field_name, None)
            if isinstance(value, datetime):
                data[field_name] = format_datetime(value, date_format, time_format)
        return data

    @classmethod
    def __get_pydantic_json_schema__(
        cls, core_schema: CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        fields_schema = {
            key: value for key, value in core_schema.items() if key != SERIALIZER_SCHEMA_KEY
        }
        json_schema = handler.resolve_ref_schema(handler(cast(CoreSchema, fields_schema)))
        for property_schema in json_schema.get("properties", {}).values():
            _drop_iso_datetime_format(property_schema)
        return json_schema
