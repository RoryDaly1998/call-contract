from collections.abc import Mapping
from types import NoneType
from typing import Any, Never, NoReturn, TypeAliasType, TypeVar, Union, cast, get_args, get_origin

from pydantic import BaseModel

from ..exceptions import ContractError
from .models import RequestForm


class _TypeHolder[T](BaseModel):
    """A temporary wrapper that lets pydantic fill in the type parameters inside a type.

    pydantic only fills type parameters in its own classes, and list[T] is not one. So list[T]
    is put in as _TypeHolder[list[T]], pydantic fills it to give _TypeHolder[list[Issue]], and
    list[Issue] is taken back out.
    """


def get_forms(
    request_class: type[RequestForm[Any, Any]],
) -> tuple[tuple[object, ...], tuple[object, ...]]:
    """Return a request class's success forms and error forms, in the order listed.

    Walks the request bases in the class's MRO, from the request up to RequestForm[...],
    skipping mixins and bases with nothing filled in. At each base, every type parameter is
    replaced by the forms the base below gave it, or by its default. So each base's own forms
    come after those of the bases below it. Type parameters inside a generic form are filled
    the same way, so SearchResults[T] becomes SearchResults[Issue]. Unions are split, a type
    alias is replaced by the forms it stands for, Never and NoReturn are dropped and a repeated
    form keeps its first place. The forms are not checked here.

    Raises ContractError if a type parameter with no default is left unfilled, if a default or
    type alias leads back to itself, if a type alias is given too many values, or if
    RequestForm[...] is never reached, as with a bare RequestForm.
    """
    param_map: dict[TypeVar, tuple[object, ...]] = {}

    for cls in request_class.__mro__:
        if not issubclass(cls, RequestForm):
            continue

        metadata = cls.__pydantic_generic_metadata__
        origin = metadata["origin"]

        # A class with nothing filled in, such as the request itself
        # or a base used without brackets.
        if origin is None:
            continue

        # Each slot of this entry's brackets, with its type parameters filled in.
        # Values that aren't forms pass through, for Contract to reject.
        form_list = [_parse_arg(arg, param_map) for arg in metadata["args"]]

        if origin is RequestForm:
            # The walk has reached RequestForm[...], so both slots now hold every form.
            # Repeats are removed, each form keeps to the order it was first passed in.
            return _remove_repeats(form_list[0]), _remove_repeats(form_list[1])

        # These slots fill the parameters of the class these brackets belong to.
        # Only the next entry uses them, so the map is replaced, not added to.
        param_map = dict(
            zip(origin.__pydantic_generic_metadata__["parameters"], form_list, strict=True)
        )

    # No RequestForm[...] was found in the MRO and so the forms were never filled in.
    raise ContractError(
        f"{request_class.__name__} must subclass RequestForm[...] with its forms filled in"
    )


def _fill_generic_form(
    entry: object,
    param_map: Mapping[TypeVar, tuple[object, ...]],
    already_seen: frozenset[TypeVar | TypeAliasType],
) -> object:
    """Return a generic form, or other type in brackets, with its type parameters filled in.

    SearchResults[T], with T holding Issue in param_map, gives SearchResults[Issue], and
    list[T] gives list[Issue]. Each type parameter is filled by _parse_arg, and _join_forms turns
    the forms it gives back into one type. An entry with no type parameters left to fill, such
    as a plain class, is returned unchanged.

    The result is rebuilt from the form's original class with every argument, so a partly
    filled form such as Pair[Issue, T] gives the same class as writing Pair[Issue, User].
    pydantic keeps a separate class for each way a generic class is filled in.

    That includes one for None and another for NoneType, which is what a union turns None
    into. An argument that comes out as NoneType is changed back, so Page[T | None] with T
    filled as None gives Page[None]. One nested inside another type is left as pydantic built
    it, so Page[list[T | None]] gives Page[list[NoneType]].
    """
    # Check if the entry is a non-pydantic, generic type and so needs to be wrapped.
    needs_wrapping = get_origin(entry) is not None
    entry_to_fill = _TypeHolder.__class_getitem__(cast(Any, entry)) if needs_wrapping else entry

    # Returns objects without pydantic generic metadata which can't hold type parameters.
    if (
        not isinstance(entry_to_fill, type)
        or entry_to_fill is BaseModel
        or not issubclass(entry_to_fill, BaseModel)
    ):
        return entry

    parameters = entry_to_fill.__pydantic_generic_metadata__["parameters"]

    if not parameters:
        return entry

    filled_params: tuple[Any, ...] = tuple(
        _join_forms(_parse_arg(parameter, param_map, already_seen)) for parameter in parameters
    )

    # The class with no brackets, such as Pair. Its origin is None if it has no brackets already.
    generic_class = entry_to_fill.__pydantic_generic_metadata__["origin"] or entry_to_fill

    # Filling entry_to_fill directly works out every argument, but gives a new class when it was
    # partly filled. pydantic's types also allow a PydanticRecursiveRef, which it returns only
    # while still building this same class, so the cast is safe here.
    filled_entry = cast(type[BaseModel], entry_to_fill[filled_params])

    # Every argument, such as (Issue, User) for Pair[Issue, T] with T filled as User. A union
    # turns None into NoneType, which pydantic builds a different class for, so it is changed
    # back. Only the arguments themselves are checked, not the types nested inside them.
    all_args: tuple[Any, ...] = tuple(
        None if arg is NoneType else arg
        for arg in filled_entry.__pydantic_generic_metadata__["args"]
    )

    # If entry was wrapped, take it back out of _TypeHolder, as list[Issue]. If not, put the
    # filled arguments back in the form's brackets, as Pair[Issue, User].
    return all_args[0] if needs_wrapping else generic_class[all_args]


def _holds_placeholder(value: object) -> bool:
    """Return True if the value contains pydantic's placeholder for a recursive loop.

    pydantic puts one in a type parameter's default that leads back to itself, such as
    [T = SearchResults[T]]. It can be at any depth, as in list[SearchResults[T]].
    """
    # The placeholder's class is private to pydantic, so it is recognised by name.
    if type(value).__name__ == "PydanticRecursiveRef":
        return True

    # Fetches what's in a type's brackets, from metadata for a pydantic class or get_args if not.
    metadata = getattr(value, "__pydantic_generic_metadata__", None)
    args = metadata["args"] if metadata else get_args(value)

    # Callable gives its parameters as a plain list, which get_args can't look inside.
    if isinstance(value, list):
        args = value

    # Search through every layer.
    return any(_holds_placeholder(arg) for arg in args)


def _join_forms(forms: tuple[object, ...]) -> object:
    """Join a tuple of forms into one type, the reverse of _unpack_union.

    Several forms give their union and one form gives itself. No forms give Never, so that the
    type parameter still has a value and the ones after it keep their places. pydantic rejects
    Never if the form being filled cannot use it.
    """
    if not forms:
        return Never

    # One form is not joined, because Union[(None,)] gives NoneType instead of None.
    if len(forms) == 1:
        return forms[0]

    return Union[forms]  # noqa: UP007


def _parse_alias(
    entry: object,
    param_map: Mapping[TypeVar, tuple[object, ...]],
    already_seen: frozenset[TypeVar | TypeAliasType],
) -> tuple[object, ...]:
    """Return the forms a type alias stands for, with its type parameters filled in.

    With type WithShared[E] = E | RateLimited, WithShared[NotFound] gives NotFound and
    RateLimited. The values in the brackets are written outside the alias, so they are filled
    in from param_map. The definition is filled in from param_map too, with the alias's own type
    parameters added, because an alias written inside a generic class can use that class's type
    parameters. One left out of the brackets takes its default.

    Raises ContractError if the alias is given more values than it has type parameters, or if
    it is in already_seen, which means it leads back to itself.
    """
    # Cast is used here to quieten type checkers. Using get_origin where _parse_alias is
    # called ensures that if entry is not a TypeAliasType then its origin is.
    alias = cast(TypeAliasType, get_origin(entry) or entry)

    # Raise an error if the alias leads to recursion.
    if alias in already_seen:
        raise ContractError(
            f"The type alias {alias.__name__} leads back to itself, so its forms can never be "
            "worked out. Change it so that it ends in forms."
        )

    # An alias can also have type parameters written as *Ts or **P, which cannot stand for a
    # form and are not supported. The cast tells type checkers to expect only ordinary ones,
    # such as E.
    type_params = cast(tuple[TypeVar, ...], alias.__type_params__)

    # Python allows more values than type parameters, and the extra ones would be lost without
    # an error.
    if len(get_args(entry)) > len(type_params):
        raise ContractError(
            f"The type alias {alias.__name__} was given {len(get_args(entry))} values in square "
            f"brackets, but takes at most {len(type_params)}."
        )

    arg_list = [_parse_arg(arg, param_map, already_seen) for arg in get_args(entry)]

    # An alias written inside a generic class can use that class's type parameters, so the caller's
    # values are kept. Any for the alias's own type parameters are removed, or one left out of the
    # brackets would take the caller's value instead of its default.
    outer_map = {key: forms for key, forms in param_map.items() if key not in type_params}

    # Add the values in the alias's brackets. strict=False because some can be left out.
    alias_map = {**outer_map, **dict(zip(type_params, arg_list, strict=False))}

    return _parse_arg(alias.__value__, alias_map, already_seen | {alias})


def _parse_arg(
    arg: object,
    param_map: Mapping[TypeVar, tuple[object, ...]],
    already_seen: frozenset[TypeVar | TypeAliasType] = frozenset(),
) -> tuple[object, ...]:
    """Return the forms in one slot of a request base, with its type parameters filled in.

    A type parameter takes the forms param_map holds for it, or else its default, which is
    filled in the same way. A type parameter with neither raises ContractError. A type alias
    is passed to _parse_alias, which gives the forms it stands for. Any other entry is passed
    to _fill_generic_form, which fills the type parameters inside its brackets.

    already_seen holds the type aliases and the type parameter defaults being followed on this
    path, so one that leads back to itself raises ContractError instead of looping forever.
    """
    parsed_arg: tuple[object, ...] = ()

    for entry in _unpack_union(arg):
        if isinstance(entry, TypeVar):
            if entry in param_map:
                # The layer below filled this type parameter, so use its forms.
                parsed_arg += param_map[entry]
            elif entry.has_default():
                if entry in already_seen or _holds_placeholder(entry.__default__):
                    # A default seen twice is a loop. pydantic can reach the loop first, and
                    # leaves a placeholder in the default where it stopped.
                    raise ContractError(
                        f"The default of type parameter {entry.__name__} leads back to itself, "
                        "so it can never be filled. Fill it in with square brackets, or give it "
                        "a default that ends in a form."
                    )
                # Fill the default the same way, since it can be a union,
                # another type parameter or a generic form.
                parsed_arg += _parse_arg(entry.__default__, param_map, already_seen | {entry})
            else:
                # Nothing filled this type parameter and it has no default.
                raise ContractError(
                    f"Type parameter {entry.__name__} is left unfilled and has no default. Fill "
                    "it in with square brackets where its class is used, or give it a default."
                )
        elif isinstance(get_origin(entry) or entry, TypeAliasType):
            parsed_arg += _parse_alias(entry, param_map, already_seen)
        else:
            # Fill unresolved type parameters such as those in a nested generic form.
            parsed_arg += (_fill_generic_form(entry, param_map, already_seen),)

    return parsed_arg


def _remove_repeats(forms: tuple[object, ...]) -> tuple[object, ...]:
    """Return the forms with each repeat removed, keeping the first place of each.

    Forms count as repeats if they are the same object or equal with ==. They are never compared
    by hash, so a value that cannot be hashed, such as Annotated[Ok, {"x": 1}], is kept for
    Contract to reject rather than raising here.
    """
    unique_forms: list[object] = []

    for form in forms:
        if form not in unique_forms:
            unique_forms.append(form)

    return tuple(unique_forms)


def _unpack_union(target: object) -> tuple[object, ...]:
    """Return the members of one slot value as a tuple, with Never and NoReturn dropped.

    A union gives its members in the order written. Anything else gives itself, so a generic
    form such as Page[Item] stays whole. NoReturn is dropped like Never, because type checkers
    treat the two as the same type, though at runtime they are different objects.
    """
    if isinstance(target, Union):
        forms = get_args(target)
    else:
        forms = (target,)

    return tuple(form for form in forms if form is not Never and form is not NoReturn)
