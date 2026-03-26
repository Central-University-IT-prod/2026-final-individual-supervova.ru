from pathlib import Path
from typing import Any

from lark import Lark, Transformer, v_args

from src.application.interfaces.targeting import TargetingRuleParser
from src.domain.targeting.exceptions import TargetingRuleDSLParseError
from src.domain.targeting.value_objects.operators import (
    AndOperator,
    ComparisonOperator,
    ComparisonOperatorEnum,
    NotOperator,
    OrOperator,
)
from src.domain.targeting.value_objects.targeting_rule import TargetingRule
from src.domain.targeting.value_objects.term import DSLTerm

_GRAMMAR_PATH = Path(__file__).parent / "grammar.lark"


class TargetingTransformer(Transformer):
    @v_args(inline=True)
    def start(self, expression: DSLTerm) -> DSLTerm:
        return expression

    def or_expr(self, args: list[Any]) -> DSLTerm:
        terms = [arg for arg in args if isinstance(arg, DSLTerm)]
        if len(terms) == 1:
            return terms[0]
        return OrOperator(tuple(terms))

    def and_expr(self, args: list[Any]) -> DSLTerm:
        terms = [arg for arg in args if isinstance(arg, DSLTerm)]
        if len(terms) == 1:
            return terms[0]
        return AndOperator(tuple(terms))

    @v_args(inline=True)
    def not_(self, expr: DSLTerm) -> DSLTerm:
        return NotOperator(expr)

    @v_args(inline=True)
    def comparison(self, left: str, op_tree: Any, right: Any) -> DSLTerm:
        op_token = str(op_tree.children[0]).upper() if hasattr(op_tree, "children") else str(op_tree).upper()

        # normalize spaces
        op_token = " ".join(op_token.split())

        try:
            op_enum = ComparisonOperatorEnum(op_token)
        except ValueError as e:
            msg = f"Unknown operator: {op_token}"
            raise TargetingRuleDSLParseError(msg, position=0, near=op_token) from e
        return ComparisonOperator(key=left, operator=op_enum, value=right)

    @v_args(inline=True)
    def field(self, *parts: str) -> str:
        return ".".join(str(p) for p in parts)

    @v_args(inline=True)
    def value(self, val: Any) -> Any:
        return val

    def list(self, args: list[Any]) -> list[Any]:
        return args

    @v_args(inline=True)
    def STRING(self, s: str) -> str:
        return str(s)[1:-1]  # remove quotes

    @v_args(inline=True)
    def NUMBER(self, n: str) -> int | float:
        n_str = str(n)
        if "." in n_str:
            return float(n_str)
        return int(n_str)

    @v_args(inline=True)
    def BOOLEAN(self, b: str) -> bool:
        return str(b).lower() == "true"

    @v_args(inline=True)
    def DATE(self, d: str) -> str:
        return str(d)


class LarkTargetingRuleParser(TargetingRuleParser):
    def __init__(self) -> None:
        self._parser = Lark.open(_GRAMMAR_PATH, parser="lalr", start="start")
        self._transformer = TargetingTransformer()

    def parse(self, raw: str) -> TargetingRule:
        if not raw.strip():
            msg = "Targeting rule string cannot be empty"
            raise TargetingRuleDSLParseError(msg, position=0, near="")
        try:
            tree = self._parser.parse(raw)
            term: DSLTerm = self._transformer.transform(tree)
        except Exception as e:
            position = 0
            near = ""
            if hasattr(e, "pos_in_stream"):
                position = e.pos_in_stream
            if hasattr(e, "get_context"):
                near = e.get_context(raw)
            msg = f"Failed to parse rule: {e!s}"
            raise TargetingRuleDSLParseError(msg, position=position, near=near) from e

        return TargetingRule(raw=raw, term=term)
