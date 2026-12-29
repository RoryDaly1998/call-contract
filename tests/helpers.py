from types import new_class
from typing import Never, TypedDict

from pydantic import BaseModel

from call_contract.forms import ErrorForm, RequestForm, SuccessForm

type PlainAlias = FirstSuccess | SecondSuccess
type OneParameterAlias[A] = A | SharedError
type TwoParameterAlias[A, B] = A | B


class FirstSuccess(SuccessForm):
    pass


class SecondSuccess(SuccessForm):
    pass


class FirstError(ErrorForm):
    pass


class SecondError(ErrorForm):
    pass


class ThirdError(ErrorForm):
    pass


class SharedError(ErrorForm):
    pass


class SecondSharedError(ErrorForm):
    pass


class FirstItem(TypedDict):
    number: int
    title: str


class SecondItem(TypedDict):
    login: str


class GenericForm[T](SuccessForm):
    total_count: int
    items: list[T]


class TwoParameterForm[A, B](SuccessForm):
    first: A | None = None
    second: B | None = None


class ThreeParameterForm[A, B, C](SuccessForm):
    first: A
    second: B
    third: C


class OptionalFieldForm[T](SuccessForm):
    value: T | None = None


class OtherForms:
    class FirstSuccess(SuccessForm):
        pass


class SelfContainingForm[T](SuccessForm):
    value: T
    children: list[SelfContainingForm[T]]


class PlainClass:
    pass


class GenericClass[T]:
    pass


class GenericModel[T](BaseModel):
    cursor: T | None = None


class SharedErrorRequestForm[S: SuccessForm, E: ErrorForm = Never](RequestForm[S, E | SharedError]):
    pass


class TwoSharedErrorsRequestForm[S: SuccessForm, E: ErrorForm = Never](
    SharedErrorRequestForm[S, E | SecondSharedError]
):
    pass


class FixedSuccessRequestForm[E: ErrorForm = Never](RequestForm[FirstSuccess, E | SharedError]):
    pass


class ReorderedParametersRequestForm[E: ErrorForm, T, S: SuccessForm](RequestForm[S, E]):
    pass


def build_request(*bases):
    return new_class("Request", bases)


(ALIAS_PARAMETER,) = OneParameterAlias.__type_params__
