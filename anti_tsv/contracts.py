"""Input schema vocabulary shared by workflow tools and the stdio adapter."""

import re


def fields(**properties):
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}


IDENTIFIER = {"type": "string", "maxLength": 128, "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$"}
REVISION = {"type": "integer", "minimum": 1, "maximum": 2_147_483_647}


def choices(*values):
    return {"type": "string", "enum": list(values)}


def prose(maximum=512):
    return {"type": "string", "minLength": 1, "maxLength": maximum}


def validate(value, schema, path="arguments"):
    """Enforce the closed subset of JSON Schema used by the public tool catalog."""
    kind = schema["type"]
    expected = {"object": dict, "string": str, "integer": int, "boolean": bool}[kind]
    if type(value) is not expected:
        raise ValueError(f"{path} must be {kind}")
    if kind == "object":
        if set(value) != set(schema["properties"]):
            raise ValueError(f"{path} must contain exactly {', '.join(schema['properties'])}")
        for key, child in schema["properties"].items():
            validate(value[key], child, f"{path}.{key}")
    elif kind == "integer" and not schema["minimum"] <= value <= schema["maximum"]:
        raise ValueError(f"{path} must be between {schema['minimum']} and {schema['maximum']}")
    elif kind == "string":
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", len(value)):
            raise ValueError(f"{path} length is outside its allowed range")
        if "pattern" in schema and not re.fullmatch(schema["pattern"], value):
            raise ValueError(f"{path} has an invalid format")
        if "enum" in schema and value not in schema["enum"]:
            raise ValueError(f"{path} must be one of {', '.join(schema['enum'])}")
