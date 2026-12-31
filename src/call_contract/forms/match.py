from typing import TYPE_CHECKING

from pydantic import ValidationError

if TYPE_CHECKING:
    from ..contract import Contract
    from .models import ErrorForm, SuccessForm


def find_matching_form(
    contract: type[Contract], body: bytes, status_code: int
) -> SuccessForm | ErrorForm | None:
    """Return the first of a contract's forms that a response fits, filled in from its body.

    The success forms are tried first, then the error forms, each in the order the request lists
    them. A success form can only match a 2xx status. An error form can match any status, because
    some APIs send errors with a 200.

    Returns None if no form fits, including when the body is not a JSON object. The response's
    parts are passed in separately so that matching does not depend on httpx2.
    """
    # Both loops compare with None, because a matched form can count as false, such as one that
    # defines __len__ and holds an empty list.
    for form in contract._success_forms:
        if 200 <= status_code < 300:
            if (matched_form := _validate_form(form, body)) is not None:
                return matched_form

    for form in contract._error_forms:
        if (matched_form := _validate_form(form, body)) is not None:
            return matched_form

    return None


def _validate_form(
    form: type[SuccessForm] | type[ErrorForm], body: bytes
) -> SuccessForm | ErrorForm | None:
    """Return the form filled in from the body, or None if the body does not fit it."""
    try:
        return form.model_validate_json(body)
    except ValidationError:
        return None
