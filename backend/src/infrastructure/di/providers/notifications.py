from collections.abc import AsyncIterator

from dishka import Provider, Scope, provide
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.commands.notification.create_rule.handler import CreateNotificationRuleUsecase
from src.application.commands.notification.delete_rule.handler import DeleteNotificationRuleUsecase
from src.application.commands.notification.update_rule.handler import UpdateNotificationRuleUsecase
from src.application.ports.notification_dispatcher import NotificationDispatcher
from src.application.queries.notification.list_rules.interface import ListNotificationRulesQuery
from src.domain.notification.repository import NotificationRuleRepository
from src.domain.notification.value_objects import NotificationChannelType
from src.infrastructure.config.settings import Settings
from src.infrastructure.notifications.dispatcher import NotificationDispatcherImpl
from src.infrastructure.notifications.email import EmailNotificationSender
from src.infrastructure.notifications.slack import SlackNotificationSender
from src.infrastructure.notifications.telegram import TelegramNotificationSender
from src.infrastructure.persistence.postgres.queries.notification.list_rules import (
    SqlAlchemyListNotificationRulesQuery,
)
from src.infrastructure.persistence.postgres.repositories.notification_rule import (
    SqlAlchemyNotificationRuleRepository,
)


class NotificationRepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_notification_rule_repository(self, session: AsyncSession) -> NotificationRuleRepository:
        return SqlAlchemyNotificationRuleRepository(session)


class NotificationQueryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_list_notification_rules_query(self, session: AsyncSession) -> ListNotificationRulesQuery:
        return SqlAlchemyListNotificationRulesQuery(session)


class NotificationUseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_create_notification_rule_usecase(
        self,
        repo: NotificationRuleRepository,
    ) -> CreateNotificationRuleUsecase:
        return CreateNotificationRuleUsecase(repo=repo)

    @provide
    def get_update_notification_rule_usecase(
        self,
        repo: NotificationRuleRepository,
    ) -> UpdateNotificationRuleUsecase:
        return UpdateNotificationRuleUsecase(repo=repo)

    @provide
    def get_delete_notification_rule_usecase(
        self,
        repo: NotificationRuleRepository,
    ) -> DeleteNotificationRuleUsecase:
        return DeleteNotificationRuleUsecase(repo=repo)


class NotificationSendersProvider(Provider):
    """Creates channel senders once at application startup (Scope.APP).

    Bot / AsyncWebClient hold aiohttp connection pools — creating them per-request
    would leak file descriptors and exhaust the OS socket limit under any real load.
    """

    @provide(scope=Scope.APP)
    async def get_telegram_sender(
        self,
        settings: Settings,
    ) -> AsyncIterator[TelegramNotificationSender | None]:
        token = settings.TELEGRAM_BOT_TOKEN.get_secret_value()
        if not token:
            yield None
            return
        sender = TelegramNotificationSender(token)
        yield sender
        await sender.close()

    @provide(scope=Scope.APP)
    def get_slack_sender(
        self,
        settings: Settings,
    ) -> SlackNotificationSender | None:
        token = settings.SLACK_BOT_TOKEN.get_secret_value()
        return SlackNotificationSender(token) if token else None

    @provide(scope=Scope.APP)
    def get_email_sender(
        self,
        settings: Settings,
    ) -> EmailNotificationSender | None:
        if not settings.SMTP_USER:
            return None
        return EmailNotificationSender(
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD.get_secret_value(),
            from_address=settings.SMTP_FROM,
            use_tls=settings.SMTP_USE_TLS,
        )


class NotificationDispatcherProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_notification_dispatcher(
        self,
        repo: NotificationRuleRepository,
        redis: Redis,
        settings: Settings,
        tg_sender: TelegramNotificationSender | None,
        slack_sender: SlackNotificationSender | None,
        email_sender: EmailNotificationSender | None,
    ) -> NotificationDispatcher:
        senders: dict[NotificationChannelType, object] = {}
        if tg_sender is not None:
            senders[NotificationChannelType.TELEGRAM] = tg_sender
        if slack_sender is not None:
            senders[NotificationChannelType.SLACK] = slack_sender
        if email_sender is not None:
            senders[NotificationChannelType.EMAIL] = email_sender

        return NotificationDispatcherImpl(
            repo=repo,
            redis=redis,
            senders=senders,
            environment=settings.ENVIRONMENT,
        )
