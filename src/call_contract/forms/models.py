from typing import TYPE_CHECKING, ClassVar, Never

from pydantic import BaseModel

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
    """

    _contract: ClassVar[type[Contract]]
