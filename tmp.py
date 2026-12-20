from typing import Never

from call_contract.forms import ErrorForm, RequestForm, SuccessForm, get_forms


class Ok(SuccessForm):
    pass


class NotFound(ErrorForm):
    pass


class TimeOut(ErrorForm):
    pass


class AsteroidStrike(ErrorForm):
    pass


class Tornado(ErrorForm):
    pass


class Tsunami(ErrorForm):
    pass


class RequestBase[S: SuccessForm, E: ErrorForm = Never](RequestForm[S, E | TimeOut | NotFound]):
    pass


class SecondRequestBase[S: SuccessForm, E: ErrorForm = Never](RequestBase[S, E | AsteroidStrike]):
    pass


class Request(SecondRequestBase[Ok, Tornado | Tsunami]):
    pass


class RequestWithoutErrors(RequestForm[Ok]):
    pass


print(Request.__mro__)
for cls in Request.__mro__:
    print(getattr(cls, "__pydantic_generic_metadata__", None))
get_forms(Request)
