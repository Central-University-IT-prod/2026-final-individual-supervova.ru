from __future__ import annotations

from enum import StrEnum
from operator import eq, ge, gt, le, lt, ne
from typing import TYPE_CHECKING, Any, cast

from src.domain.targeting.exceptions import TargetingRuleIncorrectContainsError
from src.domain.targeting.value_objects.term import DSLTerm

if TYPE_CHECKING:
    from collections.abc import Callable


class ComparisonOperatorEnum(StrEnum):
    EQ = "=="
    NEQ = "!="
    IN = "IN"
    NOT_IN = "NOT IN"
    GT = ">"
    GTE = ">="
    LT = "<"
    LTE = "<="


class LogicOperatorEnum(StrEnum):
    AND = "AND"
    OR = "OR"
    NOT = "NOT"


def _format_term_by_priority(item: DSLTerm, parent_priority: int) -> str:
    if isinstance(item, BracketsOperator):
        cur_item: DSLTerm = item
        while isinstance(cur_item, BracketsOperator):
            cur_item = cur_item.item
        if cur_item.priority >= parent_priority:
            return str(cur_item)
        return f"({cur_item!s})"
    return str(item)


class TrueTerm(DSLTerm):
    priority = 6

    def __str__(self) -> str:
        return "true"

    def normalize_str(self) -> str:
        return str(self)

    def calculate(self, values: dict[str, Any]) -> bool:  # noqa: ARG002
        return True

    def optimize(self) -> DSLTerm:
        return self


class FalseTerm(DSLTerm):
    priority = 6

    def __str__(self) -> str:
        return "false"

    def normalize_str(self) -> str:
        return str(self)

    def calculate(self, values: dict[str, Any]) -> bool:  # noqa: ARG002
        return False

    def optimize(self) -> DSLTerm:
        return self


class BracketsOperator(DSLTerm):
    priority = 4

    def __init__(self, item: DSLTerm) -> None:
        self.item = item

    def __str__(self) -> str:
        return "(" + str(self.item) + ")"

    def normalize_str(self) -> str:
        return str(self)

    def calculate(self, values: dict[str, Any]) -> bool:
        return self.item.calculate(values)

    def optimize(self) -> DSLTerm:
        return self.item.optimize()


# Functions for optimization was AI-assisted written (+ my second tour code was used)
def _get_negated_norms(items: list[DSLTerm]) -> set[str]:
    """Collect normalized strings of terms that appear under NOT."""
    result: set[str] = set()
    for item in items:
        if isinstance(item, NotOperator):
            inner = item.item
            while isinstance(inner, BracketsOperator):
                inner = inner.item
            result.add(inner.normalize_str())
    return result


def _flatten_items(
    items: list[DSLTerm],
    parent_type: type[OrOperator | AndOperator],
) -> list[DSLTerm]:
    """Flatten nested same-type operators and deduplicate."""
    flat: list[DSLTerm] = []
    for item in items:
        if isinstance(item, parent_type):
            flat.extend(cast("OrOperator | AndOperator", item).items)
        else:
            flat.append(item)

    seen: dict[str, DSLTerm] = {}
    for item in flat:
        norm = item.normalize_str()
        if norm not in seen:
            seen[norm] = item
    return list(seen.values())


def _remove_constants(items: list[DSLTerm], *, is_or: bool) -> list[DSLTerm] | DSLTerm:
    """Remove identity elements, short-circuit on annihilators.

    Returns a single DSLTerm if short-circuited, else filtered list.
    """
    annihilator_type = TrueTerm if is_or else FalseTerm
    identity_type = FalseTerm if is_or else TrueTerm

    for item in items:
        if isinstance(item, annihilator_type):
            return annihilator_type()

    filtered = [item for item in items if not isinstance(item, identity_type)]
    if not filtered:
        return identity_type()
    return filtered


def _detect_contradictions(items: list[DSLTerm], *, is_or: bool) -> DSLTerm | None:
    """Check for A and NOT A patterns. Returns result term or None."""
    negated_norms = _get_negated_norms(items)
    for item in items:
        if not isinstance(item, NotOperator) and item.normalize_str() in negated_norms:
            return TrueTerm() if is_or else FalseTerm()
    return None


def _apply_absorption(items: list[DSLTerm], *, is_or: bool) -> list[DSLTerm]:
    """Absorption: A OR (A AND B) -> A,  A AND (A OR B) -> A."""
    absorbed_type = AndOperator if is_or else OrOperator
    norms = {item.normalize_str() for item in items}
    result: list[DSLTerm] = []
    for item in items:
        if isinstance(item, absorbed_type):
            child_norms = {c.normalize_str() for c in cast("OrOperator | AndOperator", item).items}
            if child_norms & norms:
                continue
        result.append(item)
    return result


def _optimize(logic_operator: OrOperator | AndOperator) -> DSLTerm:
    is_or = isinstance(logic_operator, OrOperator)
    parent_type = type(logic_operator)

    items = [item.optimize() for item in logic_operator.items]

    unique = _flatten_items(items, parent_type)

    # A or true -> true, A and false -> false, A or false -> A, A and true -> A
    result = _remove_constants(unique, is_or=is_or)
    if isinstance(result, DSLTerm):
        return result

    # A and NOT A -> false, A or NOT A -> true
    contradiction = _detect_contradictions(result, is_or=is_or)
    if contradiction is not None:
        return contradiction

    # A or (A and B) -> A, A and (A or B) -> A
    result = _apply_absorption(result, is_or=is_or)

    if len(result) == 1:
        return result[0]

    return parent_type(tuple(result))


class OrOperator(DSLTerm):
    priority = 1

    def __init__(self, items: tuple[DSLTerm, ...]) -> None:
        self.str_operator = LogicOperatorEnum.OR
        self.items = items

    def __str__(self) -> str:
        return f" {self.str_operator} ".join(str(item) for item in self.items)

    def normalize_str(self) -> str:
        return f" {self.str_operator} ".join(_format_term_by_priority(item, self.priority) for item in self.items)

    def optimize(self) -> DSLTerm:
        return _optimize(self)

    def calculate(self, values: dict[str, Any]) -> bool:
        return any(item.calculate(values) for item in self.items)


class AndOperator(DSLTerm):
    priority = 2

    def __init__(self, items: tuple[DSLTerm, ...]) -> None:
        self.str_operator = LogicOperatorEnum.AND
        self.items = items

    def __str__(self) -> str:
        return f" {self.str_operator} ".join(str(item) for item in self.items)

    def normalize_str(self) -> str:
        return f" {self.str_operator} ".join(_format_term_by_priority(item, self.priority) for item in self.items)

    def optimize(self) -> DSLTerm:
        return _optimize(self)

    def calculate(self, values: dict[str, Any]) -> bool:
        return all(item.calculate(values) for item in self.items)


_OPERATOR_MAPPING: dict[ComparisonOperatorEnum, Callable[[Any, Any], bool]] = {
    ComparisonOperatorEnum.EQ: eq,
    ComparisonOperatorEnum.NEQ: ne,
    ComparisonOperatorEnum.GT: gt,
    ComparisonOperatorEnum.GTE: ge,
    ComparisonOperatorEnum.LT: lt,
    ComparisonOperatorEnum.LTE: le,
    ComparisonOperatorEnum.IN: lambda x, y: x in y,
    ComparisonOperatorEnum.NOT_IN: lambda x, y: x not in y,
}


def _compare(user_value: Any, operator: ComparisonOperatorEnum, rule_value: Any) -> bool:
    if operator in (ComparisonOperatorEnum.IN, ComparisonOperatorEnum.NOT_IN) and not isinstance(user_value, list):
        msg = f"{operator} operator requires value to be a list"
        raise TargetingRuleIncorrectContainsError(msg)
    return _OPERATOR_MAPPING[operator](user_value, rule_value)


class ComparisonOperator(DSLTerm):
    priority = 5

    def __init__(self, key: str, operator: ComparisonOperatorEnum, value: Any) -> None:
        self.key = key
        self.operator = operator
        self.value = value

    def __str__(self) -> str:
        return f"{self.key} {self.operator!s} {self.value}"

    def normalize_str(self) -> str:
        return str(self)

    def calculate(self, values: dict[str, Any]) -> bool:
        if self.key not in values:
            return False

        user_value = values[self.key]

        return _compare(user_value, self.operator, self.value)

    def optimize(self) -> DSLTerm:
        return self


class NotOperator(DSLTerm):
    priority = 3

    def __init__(self, item: DSLTerm) -> None:
        self.str_operator = LogicOperatorEnum.NOT
        self.item = item

    def __str__(self) -> str:
        return f"{self.str_operator} {self.item}"

    def normalize_str(self) -> str:
        if isinstance(self.item, BracketsOperator):
            inner = self.item.item
            if isinstance(inner, ComparisonOperator):
                return f"{self.str_operator!s} {inner}"
            return f"{self.str_operator!s} {_format_term_by_priority(self.item, self.priority)}"
        if isinstance(self.item, (OrOperator, AndOperator)) and self.item.priority < self.priority:
            return f"{self.str_operator!s} ({self.item})"

        return f"{self.str_operator!s} {self.item}"

    def calculate(self, values: dict[str, Any]) -> bool:
        return not self.item.calculate(values)

    def optimize(self) -> DSLTerm:
        optimized_inner = self.item.optimize()

        # NOT (NOT A) -> A
        if isinstance(optimized_inner, NotOperator):
            return optimized_inner.item.optimize()

        # NOT true -> false,  NOT false -> true
        if isinstance(optimized_inner, TrueTerm):
            return FalseTerm()
        if isinstance(optimized_inner, FalseTerm):
            return TrueTerm()

        # NOT (A) -> NOT A
        while isinstance(optimized_inner, BracketsOperator):
            optimized_inner = optimized_inner.item

        return NotOperator(optimized_inner)
