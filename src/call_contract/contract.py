from .exceptions import ContractError
from .forms import RequestForm


class Contract:
    """Base class for a contract, which describes one API call.

    Subclass it for each call, and define a Request class inside it that subclasses
    RequestForm[...]. A contract can also inherit its Request from another contract.
    """

    def __init_subclass__(cls) -> None:
        """Check each contract when its class is defined.

        Raises ContractError if the contract has no Request, or if its Request is not a subclass
        of RequestForm.
        """
        super().__init_subclass__()

        if (
            not hasattr(cls, "Request")
            or not isinstance(cls.Request, type)
            or not issubclass(cls.Request, RequestForm)
        ):
            raise ContractError(
                f"{cls.__name__} must have a Request class that subclasses RequestForm. Define it "
                "inside the contract, such as class Request(RequestForm[Ok])."
            )

        cls.Request._contract = cls
