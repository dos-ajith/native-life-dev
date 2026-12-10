KEYED_UPLOAD_DESCRIPTION = (
    "Multipart form. Send one file field per document key from `GET /account-roles`, named "
    "`documents[<key>]` (for example `documents[trade_licence]`); repeat the field for a key "
    "that allows more than one file. Each file must match the key's `formats`, "
    "`max_size_mb` and `max_files`, and every `required` key must be sent; otherwise 422 with "
    "`errors` entries `{field, code}` (`unknown_key`, `too_many_files`, `invalid_format`, "
    "`too_large`, `required`). Documents kept from a rejected request for the same role count "
    "as sent. The older single `document` field is still accepted, without these checks; "
    "do not send both."
)
KEYED_RESUBMIT_DESCRIPTION = (
    f"{KEYED_UPLOAD_DESCRIPTION} After a rejection, send only the documents to replace: the "
    "other keyed documents of the rejected request are copied to the new one. On a pending "
    "request, each key sent replaces that key's files."
)
