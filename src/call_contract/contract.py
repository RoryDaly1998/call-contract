from typing import Any, cast

from .exceptions import ContractError
from .forms import ErrorForm, RequestForm, SuccessForm
from .forms.read import get_forms


class Contract:
    """Base class for a contract, which describes one API call.

    Subclass it for each call, and define a Request class inside it that subclasses
    RequestForm[...]. A contract can also inherit its Request from another contract.

    A class marked base=True only holds settings for the contracts below it to share. It is not
    a call itself, so it needs no Request.
    """

    def __init_subclass__(cls, base: bool = False) -> None:
        """Check each contract when its class is defined, link its Request and read its forms.

        The link lets the client find the contract from a request alone. A class marked
        base=True is skipped. The mark is not inherited, so the contracts below it are still
        checked and linked.

        The forms are read once here, so a broken list of them is found when the contract is
        defined, not on its first call.

        Raises ContractError if the contract has no Request, if its Request is not a subclass of
        RequestForm or has more than one request base, or if get_forms cannot read the Request's
        forms.
        """
        super().__init_subclass__()

        if base:
            return

        cls.Request = _get_request(cls)
        cls.Request._contract = cls

        _check_bases(cls)

        success_forms, error_forms = get_forms(cls.Request)

        # TODO: Check that success_forms holds only SuccessForm classes and error_forms only
        # ErrorForm classes. If the check returns them with those types, the casts can go.
        cls._success_forms = cast(tuple[type[SuccessForm], ...], success_forms)
        cls._error_forms = cast(tuple[type[ErrorForm], ...], error_forms)


def _check_bases(contract: type[Contract]) -> None:
    """Check that no class the request is built on has more than one request base.

    A request base is RequestForm or a subclass of it. Each class is checked separately, so a
    base can be built on another base. Other bases, such as mixins, are not counted.

    Python allows two request bases side by side, but only one base's forms would be read and
    the rest would be lost. Raises ContractError instead, naming the class and its bases.
    """
    for cls in contract.Request.__mro__:
        request_bases = [base for base in cls.__bases__ if issubclass(base, RequestForm)]

        if len(request_bases) > 1:
            names = " and ".join(base.__name__ for base in request_bases)
            raise ContractError(
                f"{contract.__name__} has a request with more than one request base: "
                f"{cls.__name__} subclasses {names}. Subclass only one of them, and list any "
                "other error forms you need in its square brackets."
            )


def _get_request(contract: type[Contract]) -> type[RequestForm[Any, Any]]:
    """Return the Request that belongs to a contract, after checking that it is a RequestForm.

    A contract that defines its own Request gets that one back. One that inherits its Request
    gets a new copy, a subclass of the inherited one. Without it, both contracts would share one
    Request, which can only link to one of them. The contract itself is not changed.

    Raises ContractError if there is no Request, or if it is not a subclass of RequestForm.
    """
    if (
        not hasattr(contract, "Request")
        or not isinstance(contract.Request, type)
        or not issubclass(contract.Request, RequestForm)
    ):
        raise ContractError(
            f"{contract.__name__} must have a Request class that subclasses RequestForm. Define it "
            "inside the contract, such as class Request(RequestForm[Ok])."
        )

    if "Request" not in vars(contract):
        parent: Any = contract.Request

        class Request(parent):
            """A contract's own copy of its inherited Request."""

        return Request

    return contract.Request
