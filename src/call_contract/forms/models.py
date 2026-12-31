from typing import TYPE_CHECKING, ClassVar, Never

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from ..contract import Contract


class SuccessForm(BaseModel):
    """Base class for a response that means the call worked.

    Subclass it for each success response a call can get, and list the subclass in the
    request's RequestForm[...]. Its fields decide whether a response matches it.
    """


class ErrorForm(BaseModel):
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
