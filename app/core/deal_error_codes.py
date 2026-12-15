import enum


class DealErrorCode(enum.StrEnum):
    COVER_LIMIT = "deal_cover_limit"
    ITEM_MIN_ABOVE_QUANTITY = "deal_item_min_above_quantity"
    ITEM_BELOW_MIN = "deal_item_below_min"
    ALL_TOGETHER = "deal_all_together"
    BUNDLE_NEEDS_ITEMS = "deal_bundle_needs_items"
    PURCHASE_MODE_LOCKED = "deal_purchase_mode_locked"
    OUT_OF_STOCK = "deal_out_of_stock"


def deal_error(code: DealErrorCode) -> list[dict[str, str]]:
    return [{"code": code.value}]
