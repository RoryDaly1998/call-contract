from typing import Any, Never, TypeVar, Union, get_args

from pydantic import BaseModel

from .models import RequestForm


def get_forms(
    request_class: type[RequestForm[Any, Any]],
) -> tuple[tuple[object, ...], tuple[object, ...]]:
    """Return a request class's success forms and error forms, in the order listed.

    Walks the request bases in the class's MRO, from the request up to RequestForm[...],
    skipping mixins and bases with nothing filled in. At each base, every placeholder is
    replaced by the forms the base below gave it, or by its default. So each base's own forms
    come after those of the bases below it. Unions are split, Never is dropped and a repeated
    form keeps its first place. The forms are not checked here.

    Raises TypeError if a placeholder with no default is left unfilled, or if RequestForm[...]
    is never reached, as with a bare RequestForm.
    """
    param_map: dict[TypeVar, tuple[object, ...]] = {}

    for cls in request_class.__mro__:
        if not issubclass(cls, RequestForm):
            continue

        metadata = cls.__pydantic_generic_metadata__
        origin = metadata["origin"]

        if origin is None:
            continue

        form_list = [_parse_arg(arg, param_map) for arg in metadata["args"]]

        if origin is RequestForm:
            return (tuple(dict.fromkeys(form_list[0])), tuple(dict.fromkeys(form_list[1])))

        param_map = dict(
            zip(origin.__pydantic_generic_metadata__["parameters"], form_list, strict=True)
        )

    # TODO: raise ContractError once it exists.
    raise TypeError(
        f"{request_class.__name__} must subclass RequestForm[...] with its forms filled in"
    )


def _parse_arg(arg: object, param_map: dict[TypeVar, tuple[object, ...]]) -> tuple[object, ...]:
    """Return the forms in one slot of a request base, with its placeholders filled in.

    A placeholder takes the forms param_map holds for it, or else its default, which is
    filled in the same way. A placeholder with neither raises TypeError.
    """
    parsed_arg: tuple[object, ...] = ()

    for entry in _unpack_union(arg):
        if isinstance(entry, TypeVar):
            if entry in param_map:
                parsed_arg += param_map[entry]
            elif entry.has_default():
                parsed_arg += _parse_arg(entry.__default__, param_map)
            else:
                # TODO: Change to ContractError once it exists.
                raise TypeError("No argument given to parameter.")
        else:
            parsed_arg += (_resolve_missing_placeholders(entry, param_map),)

    return parsed_arg


def _resolve_missing_placeholders(
    entry: object, param_map: dict[TypeVar, tuple[object, ...]]
) -> object:
    if not isinstance(entry, type) or not issubclass(entry, BaseModel):
        return entry

    parameters = entry.__pydantic_generic_metadata__["parameters"]

    if not parameters:
        return entry

    filled_params: list[Any] = []

    for parameter in parameters:
        parsed_arg = _parse_arg(parameter, param_map)
        if not parsed_arg:
            filled_params.append(Never)
        else:
            filled_params.append(Union[parsed_arg])  # noqa: UP007

    return entry[tuple(filled_params)]


def _unpack_union(target: object) -> tuple[object, ...]:
    """Return the members of one slot value as a tuple, with Never dropped.

    A union gives its members in the order written. Anything else gives itself, so a generic
    form such as Page[Item] stays whole.
    """
    if isinstance(target, Union):
        forms = get_args(target)
    else:
        forms = (target,)

    return tuple(form for form in forms if form is not Never)
