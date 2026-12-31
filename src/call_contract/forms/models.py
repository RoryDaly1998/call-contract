from typing import TYPE_CHECKING, ClassVar, Never

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from httpx2 import Response

    from ..contract import Contract


class _ResponseForm(BaseModel):
    """Base class for SuccessForm and ErrorForm, holding what every response form shares."""

    @property
    def raw_response(self) -> Response:
        """The httpx2 response this form was matched from.

        The client stores it in the form's __dict__ after matching. It is not a pydantic field,
        so it is left out when the form is printed, dumped or compared.

        Raises AttributeError if the form was not matched from a response, such as one built by
        hand in a test.
        """
        try:
            return self.__dict__["_raw_response"]
        except KeyError:
            raise AttributeError(
                f"This {type(self).__name__} was not built from a response, so it has no "
                "raw_response. To get a form with one in a test, make the call through "
                "httpx2.MockTransport."
            ) from None


class ErrorForm(_ResponseForm):
    """Base class for a response that means the call failed.

    Subclass it for each error an API can return, and list the subclass in the request's
    RequestForm[...]. Its fields decide whether a response matches it.
    """


class RequestForm[S: SuccessForm, E: ErrorForm = Never](BaseModel):
    """Base class for the request a call sends.

    Subclass it as RequestForm[success forms, error forms]. Its fields are what the call
    sends, and its type parameters name the forms the response can match. The error forms
    can be left out.

    By default a request rejects fields it does not name, cannot be changed once it is built,
    leaves rejected values out of printed validation errors, and accepts a field's Python name
    as well as its alias. Set the pydantic setting on the subclass to change one, such as
    class Request(RequestForm[Ok], frozen=False).
    """

    # Not set on the class line, because pyright and mypy would then reject every subclass that
    # does not repeat frozen=True.
    model_config = ConfigDict(
        extra="forbid", frozen=True, hide_input_in_errors=True, validate_by_name=True
    )

    _contract: ClassVar[type[Contract]]


class SuccessForm(_ResponseForm):
    """Base class for a response that means the call worked.

    Subclass it for each success response a call can get, and list the subclass in the
    request's RequestForm[...]. Its fields decide whether a response matches it.
    """
