from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from httpx2 import Response

    from .contract import Contract
    from .forms import ErrorForm


class CallFailed(Exception):
    """Raised by Client.call when the response matches one of the contract's error forms.

    error is the matched form, and raw_response is the httpx2 response it came from.

    The message is the contract's name and the form as it prints, so SecretStr fields are
    masked. Fields kept with extra="allow" have no type, so they are never masked.
    """

    def __init__(self, contract: type[Contract], form: ErrorForm, response: Response) -> None:
        self.error: ErrorForm | None = form
        self.raw_response = response

        super().__init__(f"{contract.__name__}: {form!r}")


class ContractError(TypeError):
    """
    Raised when a contract is not defined correctly.

    The checks run when the contract's class is defined, so a broken contract fails when its
    module is imported, not on its first call.
    """


class UnexpectedResponse(CallFailed):
    """Raised when a response matches none of the contract's forms.

    It is a CallFailed, so catching CallFailed catches every failed call. error is None, because
    no form matched, and raw_response is the httpx2 response.

    The message gives only the status. The headers and body are left out because they can hold
    secrets, and no form has matched to say which values those are.
    """

    def __init__(self, raw_response: Response) -> None:
        self.error = None
        self.raw_response = raw_response

        Exception.__init__(
            self, f"The API returned {raw_response.status_code}, and no form matched."
        )
