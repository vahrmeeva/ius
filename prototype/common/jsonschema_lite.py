"""Минимальный валидатор JSON-схем (stdlib). Нужен и harness, и MCP-серверам:
валидация выполняется на ОБЕИХ сторонах границы доверия (zero trust)."""
import re


def validate(value, schema, path="$"):
    """Возвращает список ошибок (пустой список = значение валидно)."""
    errs = []
    t = schema.get("type")
    checks = {
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
        "string": lambda v: isinstance(v, str),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
    }
    if t and not checks[t](value):
        return [f"{path}: ожидался тип {t}"]
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path}: значение вне enum {schema['enum']}")
    if t == "string":
        if "minLength" in schema and len(value) < schema["minLength"]:
            errs.append(f"{path}: длина < {schema['minLength']}")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errs.append(f"{path}: длина > {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errs.append(f"{path}: не соответствует шаблону")
    if t in ("integer", "number"):
        if "minimum" in schema and value < schema["minimum"]:
            errs.append(f"{path}: значение < {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errs.append(f"{path}: значение > {schema['maximum']}")
    if t == "array":
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errs.append(f"{path}: элементов > {schema['maxItems']}")
        if "items" in schema:
            for i, it in enumerate(value):
                errs += validate(it, schema["items"], f"{path}[{i}]")
    if t == "object":
        props = schema.get("properties", {})
        for r in schema.get("required", []):
            if r not in value:
                errs.append(f"{path}: нет обязательного поля {r}")
        if schema.get("additionalProperties") is False:
            for k in value:
                if k not in props:
                    errs.append(f"{path}: лишнее поле {k}")
        for k, sub in props.items():
            if k in value:
                errs += validate(value[k], sub, f"{path}.{k}")
    return errs
