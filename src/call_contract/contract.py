from typing import Any, ClassVar

from .exceptions import ContractError
from .forms import RequestForm
from .forms.read import get_forms


class Contract:
    """Base class for a contract, which describes one API call.

    Subclass it for each call, and define a Request class inside it that subclasses
    RequestForm[...]. A contract can also inherit its Request from another contract.

    A class marked base=True only holds settings for the contracts below it to share. It is not
    a call itself, so it needs no Request.
    """

    # Declare types for typecheckers.
    _success_forms: ClassVar[tuple[object, ...]]
    _error_forms: ClassVar[tuple[object, ...]]

    def __init_subclass__(cls, base: bool = False) -> None:
        """Check each contract when its class is defined, link its Request and read its forms.

        The link lets the client find the contract from a request alone. A class marked
        base=True is skipped. The mark is not inherited, so the contracts below it are still
        checked and linked.

        A contract that inherits its Request is given its own copy, a subclass of the inherited
        one. Without it, both contracts would share one Request, which can only link to one of
        them.

        The forms are read once here, so a broken list of them is found when the contract is
        defined, not on its first call.

        Raises ContractError if the contract has no Request, if its Request is not a subclass of
        RequestForm, or if get_forms cannot read the Request's forms.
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

        cls._success_forms, cls._error_forms = get_forms(cls.Request)
