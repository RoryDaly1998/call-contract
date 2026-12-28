from typing import Never

from pydantic import BaseModel

from call_contract.forms import ErrorForm, RequestForm, SuccessForm
from tests.helpers import FirstError, FirstSuccess, SecondSuccess, SharedError

type PlainAlias = FirstSuccess | SecondSuccess
type OneParameterAlias[A] = A | SharedError
type TwoParameterAlias[A, B] = A | B


class TypeParameters[
    T,
    U,
    D = FirstSuccess,
    FirstDefault = FirstSuccess,
    SecondDefault = FirstError,
    NeverDefault = Never,
    NoneDefault = None,
    AliasDefault = PlainAlias,
](BaseModel):
    pass


class SameNameTypeParameters[T, D](BaseModel):
    pass


class OtherAliases:
    type PlainAlias = FirstError


class OtherForms:
    class FirstSuccess(SuccessForm):
        pass


class ReorderedParametersRequestForm[E: ErrorForm, T, S: SuccessForm](RequestForm[S, E]):
    pass


class SelfContainingForm[T](SuccessForm):
    value: T
    children: list[SelfContainingForm[T]]


class ThreeParameterForm[A, B, C](SuccessForm):
    first: A
    second: B
    third: C


class SelfLoop[S = S]:
    pass


class TwoStepLoop[A = B, B = A]:
    pass


class ThreeStepLoop[A = C, B = A, C = B]:
    pass


class TwoStepChain[A = FirstSuccess, B = A]:
    pass


class ThreeStepChain[A = FirstSuccess, B = A, C = B]:
    pass


(ONLY_ALIAS_PARAMETER,) = OneParameterAlias.__type_params__
FIRST_ALIAS_PARAMETER, SECOND_ALIAS_PARAMETER = TwoParameterAlias.__type_params__
SELF_LOOP = SelfLoop.__type_params__[0]
TWO_STEP_LOOP = TwoStepLoop.__type_params__[0]
THREE_STEP_LOOP = ThreeStepLoop.__type_params__[0]
TWO_STEP_CHAIN_END = TwoStepChain.__type_params__[1]
THREE_STEP_CHAIN_END = ThreeStepChain.__type_params__[2]
T, U, D, FIRST_DEFAULT, SECOND_DEFAULT, NEVER_DEFAULT, NONE_DEFAULT, ALIAS_DEFAULT = (
    TypeParameters.__pydantic_generic_metadata__["parameters"]
)
OTHER_T, OTHER_D = SameNameTypeParameters.__pydantic_generic_metadata__["parameters"]
