from typing import get_args

from call_contract.forms import ErrorForm, RequestForm, SuccessForm


class Ok(SuccessForm):
    pass


class NotFound(ErrorForm):
    pass


class TimeOut(ErrorForm):
    pass


class Request(RequestForm[Ok, NotFound | TimeOut]):
    pass


class RequestWithoutErrors(RequestForm[Ok]):
    pass


for cls in Request.__mro__:
    metadata = getattr(cls, "__pydantic_generic_metadata__", None)

    if metadata is None:
        continue

    if metadata['origin'] is RequestForm:
        print(metadata['args'])
        for cls2 in metadata['args']:
            if get_args(cls2) == ():
                print(cls2.__name__)
            else:
                for cls3 in get_args(cls2):
                    print(cls3.__name__)
