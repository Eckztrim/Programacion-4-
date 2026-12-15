"""Validación de entrada y serialización de salida con marshmallow (semana 10)."""
from marshmallow import EXCLUDE, Schema, ValidationError, fields, validate


class _In(Schema):
    class Meta:
        unknown = EXCLUDE


class RegisterSchema(_In):
    username = fields.Str(required=True, validate=validate.Regexp(r"^[A-Za-z0-9_]{3,32}$",
                          error="3-32 caracteres: letras, números o _"))
    password = fields.Str(required=True, validate=validate.Length(min=8, max=128))


class LoginSchema(_In):
    username = fields.Str(required=True)
    password = fields.Str(required=True)


class FolderSchema(_In):
    name = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    parent_id = fields.Int(allow_none=True, load_default=None)


class FileUpdateSchema(_In):
    # sin load_default: si la clave no viene, no se toca ese campo
    name = fields.Str(validate=[validate.Length(min=1, max=255),
                                validate.Regexp(r"^[^/\\]+$", error="No puede contener / o \\")])
    folder_id = fields.Int(allow_none=True)


class ShareLinkSchema(_In):
    ttl_seconds = fields.Int(load_default=3600, validate=validate.Range(min=60, max=86400))


class ShareUserSchema(_In):
    username = fields.Str(required=True)


class FolderOut(Schema):
    id = fields.Int()
    name = fields.Str()
    parent_id = fields.Int(allow_none=True)
    created_at = fields.DateTime()


class FileOut(Schema):
    id = fields.Int()
    original_name = fields.Str()
    size = fields.Int()
    mime = fields.Str()
    sha256 = fields.Str(allow_none=True)
    scan_status = fields.Str()
    folder_id = fields.Int(allow_none=True)
    owner = fields.Function(lambda f: f.owner.username)
    created_at = fields.DateTime()
    deleted_at = fields.DateTime(allow_none=True)


def load(schema, data):
    if not isinstance(data, dict):
        raise ValidationError({"_schema": ["Se esperaba un objeto JSON"]})
    return schema.load(data)
