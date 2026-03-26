from dishka import Provider, Scope, provide

from src.application.interfaces.targeting import TargetingRuleParser
from src.infrastructure.dsl.parser import LarkTargetingRuleParser


class TargetingRuleParserProvider(Provider):
    @provide(scope=Scope.APP)
    def provide_parser(self) -> TargetingRuleParser:
        return LarkTargetingRuleParser()
