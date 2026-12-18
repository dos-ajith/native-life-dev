from app.core.messages import AIMessages
from app.models.ai_draft import AIDraftKind
from app.models.deal import (
    DELIVERY_OPTIONS_BY_DELIVERER,
    DealDeliveredBy,
    DealDeliveryOption,
    DealType,
)
from app.schemas.ai import AIInputKind, AINextStepRead, AIOptionRead
from app.schemas.ai_deal_draft import MISSING_PICKUP_OR_DELIVERY

DEAL_TYPE_FIELD = "deal_type"
DELIVERED_BY_FIELD = "delivered_by"
DELIVERY_OPTIONS_FIELD = "delivery_options"
PICKUP_FIELD = "pickup_location"

STEP_ORDER = (
    "name",
    DEAL_TYPE_FIELD,
    "items",
    "starts_at",
    "valid_until",
    DELIVERED_BY_FIELD,
    DELIVERY_OPTIONS_FIELD,
    PICKUP_FIELD,
)
STEP_FIELD_FOR_MISSING = {MISSING_PICKUP_OR_DELIVERY: PICKUP_FIELD}
DATETIME_FIELDS = frozenset({"starts_at", "valid_until"})

DEAL_TYPE_LABELS = {
    DealType.DEAL: AIMessages.DEAL_OPTION_TYPE_DEAL,
    DealType.BULK_DEAL: AIMessages.DEAL_OPTION_TYPE_BULK,
}

DELIVERED_BY_LABELS = {
    DealDeliveredBy.DEAL_CREATOR: AIMessages.DEAL_OPTION_DELIVERED_BY_CREATOR,
    DealDeliveredBy.BUSINESS: AIMessages.DEAL_OPTION_DELIVERED_BY_BUSINESS,
    DealDeliveredBy.DELIVERY_PARTNER: AIMessages.DEAL_OPTION_DELIVERED_BY_PARTNER,
}

DELIVERY_OPTION_LABELS = {
    DealDeliveryOption.SELF_PICKUP: AIMessages.DEAL_OPTION_SELF_PICKUP,
    DealDeliveryOption.INSTANT: AIMessages.DEAL_OPTION_INSTANT,
    DealDeliveryOption.ROUTE: AIMessages.DEAL_OPTION_ROUTE,
    DealDeliveryOption.GROUP: AIMessages.DEAL_OPTION_GROUP,
}

STEP_QUESTIONS = {
    "name": AIMessages.DEAL_QUESTION_NAME,
    DEAL_TYPE_FIELD: AIMessages.DEAL_QUESTION_TYPE,
    "items": AIMessages.DEAL_QUESTION_ITEMS,
    "starts_at": AIMessages.DEAL_QUESTION_STARTS_AT,
    "valid_until": AIMessages.DEAL_QUESTION_VALID_UNTIL,
    DELIVERED_BY_FIELD: AIMessages.DEAL_QUESTION_DELIVERED_BY,
    DELIVERY_OPTIONS_FIELD: AIMessages.DEAL_QUESTION_DELIVERY,
    PICKUP_FIELD: AIMessages.DEAL_QUESTION_PICKUP,
}

ALL_DELIVERY_OPTIONS_ID = "all"

CONFIRM_OPTIONS = (
    ("confirm", AIMessages.DEAL_OPTION_CONFIRM),
    ("cancel", AIMessages.DEAL_OPTION_CANCEL),
    ("change", AIMessages.DEAL_OPTION_CHANGE),
)


def _step(
    field: str | None, input_kind: AIInputKind, options: list[AIOptionRead] | None = None
) -> AINextStepRead:
    return AINextStepRead(
        flow=AIDraftKind.DEAL, field=field, input=input_kind, options=options or []
    )


def step_question(step: AINextStepRead) -> str:
    if step.field is None:
        return AIMessages.DEAL_QUESTION_CONFIRM
    return STEP_QUESTIONS[step.field]


def next_step_field(missing: list[str]) -> str | None:
    fields = {STEP_FIELD_FOR_MISSING.get(name, name) for name in missing}
    return next((field for field in STEP_ORDER if field in fields), None)


def _delivered_by_options() -> list[AIOptionRead]:
    return [
        AIOptionRead(
            id=delivered_by.value,
            label=label,
            prompt=AIMessages.DEAL_OPTION_DELIVERED_BY_PROMPT.format(name=label),
        )
        for delivered_by, label in DELIVERED_BY_LABELS.items()
    ]


def _delivery_options(delivered_by: DealDeliveredBy | None) -> list[AIOptionRead]:
    allowed = DELIVERY_OPTIONS_BY_DELIVERER[delivered_by or DealDeliveredBy.BUSINESS]
    labels = [DELIVERY_OPTION_LABELS[option] for option in allowed]
    options = [
        AIOptionRead(id=option.value, label=label, prompt=label)
        for option, label in zip(allowed, labels, strict=True)
    ]
    options.append(
        AIOptionRead(
            id=ALL_DELIVERY_OPTIONS_ID,
            label=AIMessages.DEAL_OPTION_ALL_DELIVERY,
            prompt=AIMessages.DEAL_OPTION_ALL_DELIVERY_PROMPT.format(options=", ".join(labels)),
        )
    )
    return options


def next_deal_step(missing: list[str], delivered_by: DealDeliveredBy | None) -> AINextStepRead:
    field = next_step_field(missing)
    if field is None:
        return _step(
            None,
            AIInputKind.CONFIRM,
            [AIOptionRead(id=key, label=label, prompt=label) for key, label in CONFIRM_OPTIONS],
        )
    if field == DEAL_TYPE_FIELD:
        return _step(
            field,
            AIInputKind.CHOICE,
            [
                AIOptionRead(
                    id=deal_type.value,
                    label=label,
                    prompt=AIMessages.DEAL_OPTION_TYPE_PROMPT.format(name=label),
                )
                for deal_type, label in DEAL_TYPE_LABELS.items()
            ],
        )
    if field == DELIVERED_BY_FIELD:
        return _step(field, AIInputKind.CHOICE, _delivered_by_options())
    if field == DELIVERY_OPTIONS_FIELD:
        return _step(field, AIInputKind.CHOICE, _delivery_options(delivered_by))
    return _step(field, AIInputKind.DATETIME if field in DATETIME_FIELDS else AIInputKind.TEXT)
