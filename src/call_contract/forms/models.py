from typing import Never

from pydantic import BaseModel


class SuccessForm(BaseModel):
    """Baseclass for a successful API call."""


class ErrorForm(BaseModel):
    """Baseclass for an unsuccessful API call."""


class RequestForm[S: SuccessForm, E: ErrorForm = Never](BaseModel):
    """Baseclass for a request call. It can be of a success or error type."""
