from typing import Any, Never, get_args

from .models import ErrorForm, RequestForm, SuccessForm


def get_forms(
    request_class: type[RequestForm],
) -> tuple[tuple[type[SuccessForm], ...], tuple[type[ErrorForm], ...]]:
    """Return a request class's success forms and error forms, in the order listed.

    The forms are read from the RequestForm[...] the class inherits from. A class that
    inherits from a bare RequestForm, with no forms filled in, raises TypeError.
    """
    for cls in request_class.__mro__:
        metadata = getattr(cls, "__pydantic_generic_metadata__", None)

        if metadata is None:
            continue
        if metadata["origin"] is RequestForm:
            success, error = metadata["args"]
            return _unpack_union(success), _unpack_union(error)

    # TODO: raise ContractError once it exists.
    raise TypeError(
        f"{request_class.__name__} must subclass RequestForm[...] with its forms filled in"
    )


def _unpack_union(target: object) -> tuple[Any, ...]:
    """Return the forms in one slot of RequestForm[...] as a tuple.

    A union gives each non-Never class in it, a single class gives itself, and Never gives nothing.
    """
    if target is Never:
        return ()

    inner = get_args(target)
    if not inner:
        return (target,)
    return tuple(form for form in inner if form is not Never)
