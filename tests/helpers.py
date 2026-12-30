from types import NoneType, new_class
from typing import Never, NoReturn, TypedDict

from pydantic import BaseModel

from call_contract.forms import ErrorForm, RequestForm, SuccessForm

type AllDefaultsAlias[A = FirstError] = A | SharedError
type FormInsideItselfAlias = GenericForm[FormInsideItselfAlias]
type OneParameterAlias[A] = A | SharedError
type PlainAlias = FirstSuccess | SecondSuccess
type TwoParameterAlias[A, B] = A | B


class EqualToOtherClasses(type(BaseModel)):
    def __eq__(cls, other):
        return any(other is value for value in (cls, BaseModel, Never, NoneType, NoReturn))

    __hash__ = type.__hash__


class FirstError(ErrorForm):
    pass


class FirstItem(TypedDict):
    number: int
    title: str


class FirstSuccess(SuccessForm):
    pass


class SharedError(ErrorForm):
    pass


class FixedSuccessRequestForm[E: ErrorForm = Never](RequestForm[FirstSuccess, E | SharedError]):
    pass


class FormEqualToOtherClasses[T](SuccessForm, metaclass=EqualToOtherClasses):
    value: T | None = None


class GenericClass[T]:
    pass


class GenericForm[T](SuccessForm):
    total_count: int
    items: list[T]


class GenericFormSubclass[T](GenericForm[T]):
    pass


class GenericModel[T](BaseModel):
    cursor: T | None = None


class OptionalFieldForm[T](SuccessForm):
    value: T | None = None


class OtherForms:
    class FirstSuccess(SuccessForm):
        pass


class PlainClass:
    pass


class PydanticRecursiveRef(SuccessForm):
    pass


class ReorderedParametersRequestForm[E: ErrorForm, T, S: SuccessForm](RequestForm[S, E]):
    pass


class SecondError(ErrorForm):
    pass


class SecondItem(TypedDict):
    login: str


class SecondSharedError(ErrorForm):
    pass


class SecondSuccess(SuccessForm):
    pass


class SelfContainingForm[T](SuccessForm):
    value: T
    children: list[SelfContainingForm[T]]


class SharedErrorRequestForm[S: SuccessForm, E: ErrorForm = Never](RequestForm[S, E | SharedError]):
    pass


class ThirdError(ErrorForm):
    pass


class ThreeParameterForm[A, B, C](SuccessForm):
    first: A
    second: B
    third: C


class TwoParameterForm[A, B](SuccessForm):
    first: A | None = None
    second: B | None = None


class TwoSharedErrorsRequestForm[S: SuccessForm, E: ErrorForm = Never](
    SharedErrorRequestForm[S, E | SecondSharedError]
):
    pass


def build_request(*bases):
    return new_class("Request", bases)


(ALIAS_PARAMETER,) = OneParameterAlias.__type_params__
(DEFAULT_ALIAS_PARAMETER,) = AllDefaultsAlias.__type_params__
FORM_INSIDE_ITSELF = FormInsideItselfAlias.__value__
