# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Validated column predicates; no eval, expressions or SQL interpolation."""

from datetime import date
import math


def validate_filters(rules, count):
    if not isinstance(rules, list):
        raise TypeError("column_filters must be a list")
    operators = {
        "contains",
        "starts_with",
        "ends_with",
        "equals",
        "not_equals",
        "gt",
        "gte",
        "lt",
        "lte",
        "between",
        "in",
        "date_between",
        "is_empty",
        "not_empty",
    }
    for rule in rules:
        if not isinstance(rule, dict) or rule.keys() - {"column", "operator", "value", "case_sensitive"}:
            raise ValueError("Invalid filter rule")
        column, op, value = rule.get("column"), rule.get("operator"), rule.get("value")
        if type(column) is not int or not 0 <= column < count or not isinstance(op, str) or op not in operators:
            raise ValueError("Invalid filter column or operator")
        if type(rule.get("case_sensitive", False)) is not bool:
            raise TypeError("case_sensitive must be bool")
        if op not in {"is_empty", "not_empty"} and "value" not in rule:
            raise ValueError("The filter requires a value")
        if op in {"contains", "starts_with", "ends_with"} and not isinstance(value, str):
            raise TypeError("A text filter requires a string")
        if op in {"gt", "gte", "lt", "lte"} and not number(value):
            raise ValueError("A numeric filter requires a finite number")
        if op in {"between", "date_between"}:
            if not isinstance(value, list) or len(value) != 2:
                raise ValueError("The range requires two bounds")
            if op == "between" and (not all(number(v) for v in value) or value[0] > value[1]):
                raise ValueError("Invalid numeric range")
            if op == "date_between":
                try:
                    bounds = [date.fromisoformat(v) if isinstance(v, str) else None for v in value]
                    if None in bounds or bounds[0] > bounds[1]:
                        raise ValueError()
                except (ValueError, TypeError):
                    raise ValueError("Use two valid ISO dates in ascending order") from None
        if op == "in" and not isinstance(value, list):
            raise TypeError("in requires a list")
        if op in {"equals", "not_equals", "in"}:
            values = value if op == "in" else [value]
            if any(
                type(v) not in (str, int, float, bool, type(None)) or isinstance(v, float) and not math.isfinite(v)
                for v in values
            ):
                raise TypeError("Use finite scalar values")


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def matches(value, rule):
    op, expected = rule["operator"], rule.get("value")
    sensitive = rule.get("case_sensitive", False)

    def normalized(v):
        return v.casefold() if isinstance(v, str) and not sensitive else v

    if op == "is_empty":
        return value is None or value == ""
    if op == "not_empty":
        return value is not None and value != ""
    if op in {"equals", "not_equals"}:
        equal = normalized(value) == normalized(expected)
        return equal if op == "equals" else not equal
    if op == "in":
        return any(normalized(value) == normalized(v) for v in expected)
    if op in {"contains", "starts_with", "ends_with"}:
        if value is None:
            return False
        text, term = normalized(str(value)), normalized(expected)
        return (
            term in text if op == "contains" else text.startswith(term) if op == "starts_with" else text.endswith(term)
        )
    if op == "date_between":
        try:
            parsed = date.fromisoformat(str(value))
            return date.fromisoformat(expected[0]) <= parsed <= date.fromisoformat(expected[1])
        except (ValueError, TypeError):
            return False
    if not number(value):
        return False
    if op == "between":
        return expected[0] <= value <= expected[1]
    return {
        "gt": lambda: value > expected,
        "gte": lambda: value >= expected,
        "lt": lambda: value < expected,
        "lte": lambda: value <= expected,
    }[op]()
