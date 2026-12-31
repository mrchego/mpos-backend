from dataclasses import asdict

import strawberry

from lrb.accounts.selectors.get_current_user_or_raise import get_current_user_or_raise
from lrb.authorization.decorators import require_permission
from lrb.communication.graphql import types
from lrb.communication.services.save_template import save_template
from lrb.communication.services.send_messages import send_messages
from lrb.core.exceptions import ApplicationError
from lrb.core.graphql.errors import format_application_error


def _run(action) -> types.CommunicationPayload:
    try:
        result = action()
    except ApplicationError as e:
        return types.CommunicationPayload(success=False, errors=[format_application_error(e)])
    return types.CommunicationPayload(success=True, recipients=result if isinstance(result, int) else 0)


@strawberry.type
class CommunicationMutation:
    @strawberry.mutation
    @require_permission("communication.send_sms")
    def send_sms(self, info: strawberry.Info, input: types.SendSmsInput) -> types.CommunicationPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: send_messages(company=user.company, user=user, **asdict(input)))

    @strawberry.mutation
    @require_permission("communication.manage_template")
    def save_message_template(self, info: strawberry.Info, input: types.TemplateInput) -> types.CommunicationPayload:
        user = get_current_user_or_raise(info)
        return _run(lambda: save_template(company_id=user.company_id, **asdict(input)))
