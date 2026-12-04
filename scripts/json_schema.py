#!/usr/bin/env python3
"""A small JSON Schema checker for the records this skill writes.

It covers the keywords the schemas under assets/schemas/ use: type, enum,
const, properties, required, additionalProperties, items, minItems,
uniqueItems, minLength, pattern, minimum, maximum, anyOf and $ref to
#/$defs/<name>. Anything else in a schema is ignored, so a schema written for
this checker also loads in an editor or a full validator.

Standard library only (Python 3.9+).
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Dict, List, Optional

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "assets" / "schemas"
TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
    "null": type(None),
}
_CACHE: Dict[str, Dict[str, object]] = {}


def load_schema(name: str) -> Dict[str, object]:
    """A schema from assets/schemas/ by record name, such as `pfui` or `review-log`."""
    if name not in _CACHE:
        _CACHE[name] = json.loads((SCHEMA_DIR / ("%s.schema.json" % name)).read_text(encoding="utf-8"))
    return _CACHE[name]


def type_matches(value: object, name: str) -> bool:
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    kind = TYPES.get(name)
    return kind is not None and isinstance(value, kind)


def describe(value: object) -> str:
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= 60 else text[:57] + "..."


class Checker:
    def __init__(self, root: Dict[str, object]) -> None:
        self.root = root
        self.errors: List[str] = []
        self.unknown: List[str] = []

    def resolve(self, schema: Dict[str, object]) -> Dict[str, object]:
        seen = 0
        while isinstance(schema.get("$ref"), str) and seen < 16:
            reference = str(schema["$ref"])
            if not reference.startswith("#/"):
                raise ValueError("unsupported $ref: %s" % reference)
            target: object = self.root
            for part in reference[2:].split("/"):
                target = target[part]  # type: ignore[index]
            schema = target  # type: ignore[assignment]
            seen += 1
        return schema

    def check(self, value: object, schema: Dict[str, object], path: str) -> None:
        schema = self.resolve(schema)
        label = path or "(root)"
        if "const" in schema and value != schema["const"]:
            self.errors.append("%s must be %s" % (label, describe(schema["const"])))
            return
        if "enum" in schema and value not in schema["enum"]:  # type: ignore[operator]
            self.errors.append("%s must be one of %s; got %s" % (label, ", ".join(describe(item) for item in schema["enum"]), describe(value)))  # type: ignore[union-attr]
            return
        expected = schema.get("type")
        if expected is not None:
            names = expected if isinstance(expected, list) else [expected]
            if not any(type_matches(value, str(name)) for name in names):
                self.errors.append("%s must be %s; got %s" % (label, " or ".join(str(name) for name in names), describe(value)))
                return
        options = schema.get("anyOf")
        if isinstance(options, list):
            passed = False
            for option in options:
                attempt = Checker(self.root)
                attempt.check(value, option, path)
                if not attempt.errors:
                    passed = True
                    self.unknown.extend(attempt.unknown)
                    break
            if not passed:
                self.errors.append("%s matches none of the allowed forms; got %s" % (label, describe(value)))
                return
        if isinstance(value, str):
            if isinstance(schema.get("minLength"), int) and len(value.strip()) < schema["minLength"]:  # type: ignore[operator]
                self.errors.append("%s must not be empty" % label)
            pattern = schema.get("pattern")
            if isinstance(pattern, str) and not re.search(pattern, value):
                self.errors.append("%s must match %s; got %s" % (label, pattern, describe(value)))
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if isinstance(schema.get("minimum"), (int, float)) and value < schema["minimum"]:  # type: ignore[operator]
                self.errors.append("%s must be at least %s" % (label, schema["minimum"]))
            if isinstance(schema.get("maximum"), (int, float)) and value > schema["maximum"]:  # type: ignore[operator]
                self.errors.append("%s must be at most %s" % (label, schema["maximum"]))
        if isinstance(value, list):
            if isinstance(schema.get("minItems"), int) and len(value) < schema["minItems"]:  # type: ignore[operator]
                self.errors.append("%s needs at least %d item(s)" % (label, schema["minItems"]))
            if schema.get("uniqueItems") is True:
                seen: List[object] = []
                for item in value:
                    if item in seen:
                        self.errors.append("%s lists %s more than once" % (label, describe(item)))
                    seen.append(item)
            items = schema.get("items")
            if isinstance(items, dict):
                for index, item in enumerate(value):
                    self.check(item, items, "%s[%d]" % (path, index))
        if isinstance(value, dict):
            properties = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
            for key in schema.get("required", []) or []:  # type: ignore[union-attr]
                if key not in value:
                    self.errors.append("%s is missing %s" % (label, key))
            additional = schema.get("additionalProperties")
            for key, item in value.items():
                child = "%s.%s" % (path, key) if path else str(key)
                if key in properties:  # type: ignore[operator]
                    self.check(item, properties[key], child)  # type: ignore[index]
                elif isinstance(additional, dict):
                    self.check(item, additional, child)
                elif additional is False:
                    self.errors.append("%s is not a known key of %s" % (key, label))
                elif properties:
                    self.unknown.append(child)


def validate(value: object, schema: Dict[str, object], unknown: Optional[List[str]] = None) -> List[str]:
    """Why a value does not fit a schema; empty when it does.

    Keys a schema does not declare are not errors (a newer version of the skill
    may have written them). Pass a list as `unknown` to collect their paths.
    """
    checker = Checker(schema)
    checker.check(value, schema, "")
    if unknown is not None:
        unknown.extend(checker.unknown)
    return checker.errors


def validate_record(name: str, value: object, unknown: Optional[List[str]] = None) -> List[str]:
    return validate(value, load_schema(name), unknown)
