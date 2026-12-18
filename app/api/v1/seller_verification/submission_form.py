from typing import Annotated

from fastapi import Depends, Form

from app.api.deps import FarmKeyedDocumentsDep, KeyedDocumentsDep
from app.core.exceptions import BusinessRuleError
from app.core.messages import FarmVerificationMessages
from app.models.seller_verification import ADDRESS_LINE_LENGTH, BUSINESS_NAME_LENGTH
from app.schemas.farm_verification import FarmVerificationWrite
from app.schemas.post import Latitude, Longitude
from app.schemas.seller_verification import SellerVerificationWrite
from app.schemas.validators import AlphanumericStr, NonBlankStr
from app.schemas.verification_submission import FarmSubmission, VerificationSubmission

SUBMISSION_DESCRIPTION = (
    "Multipart form. Saves the seller details and documents and sends them for review in one "
    "request; nothing is saved if any part is refused. Send each document in a field named "
    "`documents[<key>]`, with a `key` from `required_documents`, and repeat the field for more "
    "than one file. Farm fresh verification is optional: send `farm_latitude`, `farm_longitude` "
    "and `farm_documents[<key>]` to include it, or leave all of them out. Files sent for a key "
    "replace the earlier ones; anything not sent is kept. "
    "The payout account must be saved first."
)


def get_farm_submission(
    documents: FarmKeyedDocumentsDep,
    farm_latitude: Annotated[Latitude | None, Form()] = None,
    farm_longitude: Annotated[Longitude | None, Form()] = None,
) -> FarmSubmission | None:
    if (farm_latitude is None) != (farm_longitude is None):
        raise BusinessRuleError(FarmVerificationMessages.LOCATION_INCOMPLETE)
    if farm_latitude is None and not documents:
        return None
    location = (
        FarmVerificationWrite(latitude=farm_latitude, longitude=farm_longitude)
        if farm_latitude is not None and farm_longitude is not None
        else None
    )
    return FarmSubmission(location=location, documents=documents)


def get_verification_submission(
    business_name: Annotated[AlphanumericStr, Form(max_length=BUSINESS_NAME_LENGTH)],
    address_line: Annotated[NonBlankStr, Form(max_length=ADDRESS_LINE_LENGTH)],
    latitude: Annotated[Latitude, Form()],
    longitude: Annotated[Longitude, Form()],
    documents: KeyedDocumentsDep,
    farm: Annotated[FarmSubmission | None, Depends(get_farm_submission)],
) -> VerificationSubmission:
    details = SellerVerificationWrite(
        business_name=business_name,
        address_line=address_line,
        latitude=latitude,
        longitude=longitude,
    )
    return VerificationSubmission(details=details, documents=documents, farm=farm)


VerificationSubmissionDep = Annotated[VerificationSubmission, Depends(get_verification_submission)]
