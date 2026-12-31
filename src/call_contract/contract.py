from typing import Any

from .exceptions import ContractError
from .forms import RequestForm


class Contract:
    """Base class for a contract, which describes one API call.

    Subclass it for each call, and define a Request class inside it that subclasses
    RequestForm[...]. A contract can also inherit its Request from another contract.

    A class marked base=True only holds settings for the contracts below it to share. It is not
    a call itself, so it needs no Request.
    """

    def __init_subclass__(cls, base: bool = False) -> None:
        """Check each contract when its class is defined, and link its Request to it.

        The link lets the client find the contract from a request alone. A class marked
        base=True is skipped. The mark is not inherited, so the contracts below it are still
        checked and linked.

        A contract that inherits its Request is given its own copy, a subclass of the inherited
        one. Without it, both contracts would share one Request, which can only link to one of
        them.

        Raises ContractError if the contract has no Request, or if its Request is not a subclass
        of RequestForm.
        """
        super().__init_subclass__()

        if base:
            return

        if (
            not hasattr(cls, "Request")
            or not isinstance(cls.Request, type)
            or not issubclass(cls.Request, RequestForm)
        ):
            raise ContractError(
                f"{cls.__name__} must have a Request class that subclasses RequestForm. Define it "
                "inside the contract, such as class Request(RequestForm[Ok])."
            )

        if "Request" not in vars(cls):
            parent: Any = cls.Request

            class Request(parent):
                """A contract's own copy of its inherited Request."""

            cls.Request = Request

        cls.Request._contract = cls
