"""Conditions and effects, written as short comma-separated text.

Conditions (all must be true):  met_sam, !angry, trust>=2, trust<=0, day==3
Effects:                        met_sam, !angry, trust+=1, trust-=1, day=3
"""

import re

_CONDITION = re.compile(r"^(!?)(\w+)(?:(>=|<=|==)(-?\d+))?$")
_EFFECT = re.compile(r"^(!?)(\w+)(?:(\+=|-=|=)(-?\d+))?$")


def _parse(text, pattern):
    parts = []
    for item in filter(None, (p.replace(" ", "") for p in text.split(","))):
        match = pattern.match(item)
        if not match or (match[1] and match[3]):
            raise ValueError(f"Don't understand '{item}'")
        parts.append(match.groups())
    return parts


def check(text, flags):
    for negate, name, op, number in _parse(text, _CONDITION):
        value = flags.get(name, 0)
        if op == ">=":
            ok = value >= int(number)
        elif op == "<=":
            ok = value <= int(number)
        elif op == "==":
            ok = value == int(number)
        else:
            ok = bool(value) != bool(negate)
        if not ok:
            return False
    return True


def apply(text, flags):
    for negate, name, op, number in _parse(text, _EFFECT):
        if op == "+=":
            flags[name] = flags.get(name, 0) + int(number)
        elif op == "-=":
            flags[name] = flags.get(name, 0) - int(number)
        elif op == "=":
            flags[name] = int(number)
        else:
            flags[name] = 0 if negate else 1


def validate_condition(text):
    _parse(text, _CONDITION)


def validate_effect(text):
    _parse(text, _EFFECT)
