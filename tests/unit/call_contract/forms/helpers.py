from types import GenericAlias
from typing import Never

from pydantic import BaseModel

from call_contract.forms import ErrorForm, RequestForm, SuccessForm
from tests.helpers import (
    FirstError,
    FirstSuccess,
    GenericForm,
    PlainAlias,
    PlainClass,
    SecondSuccess,
    SharedErrorRequestForm,
    TwoParameterAlias,
)

################################
### HELPERS FOR test_read.py ###
################################


class EarlierParameterDefault[A, B = A]:
    pass


class TypeParameters[
    T,
    U,
    D = FirstSuccess,
    ErrorDefault = FirstError,
    NeverDefault = Never,
    NoneDefault = None,
    AliasDefault = PlainAlias,
](BaseModel):
    pass


EARLIER_PARAMETER, EARLIER_PARAMETER_DEFAULT = EarlierParameterDefault.__type_params__
T, U, D, ERROR_DEFAULT, NEVER_DEFAULT, NONE_DEFAULT, ALIAS_DEFAULT = (
    TypeParameters.__pydantic_generic_metadata__["parameters"]
)


### HELPERS FOR TestGetForms ###


class MixinRequestForm[S: SuccessForm, E: ErrorForm](PlainClass, RequestForm[S, E]):
    pass


class OtherClasses:
    class RequestForm:
        pass


class OtherRequestForms:
    class RequestForm[S: SuccessForm, E: ErrorForm](RequestForm[S, E]):
        pass


SUCCESS_PARAMETER, ERROR_PARAMETER = SharedErrorRequestForm.__pydantic_generic_metadata__[
    "parameters"
]


### HELPERS FOR TestFillGenericForm ###


class FormWithInheritedParameter(GenericForm):
    pass


### HELPERS FOR TestHoldsPlaceholder ###


type PlaceholderAlias = PLACEHOLDER


class LoopingDefaultRequestForm[T = GenericForm[T]](RequestForm[GenericForm[T]]):
    pass


(LOOPING_PARAMETER,) = LoopingDefaultRequestForm.__pydantic_generic_metadata__["parameters"]
PLACEHOLDER = LOOPING_PARAMETER.__default__


### HELPERS FOR TestParseAlias ###


class OtherAliases:
    type PlainAlias = FirstError


def fill_alias(alias, *values):
    return GenericAlias(alias, values)


FIRST_ALIAS_PARAMETER, SECOND_ALIAS_PARAMETER = TwoParameterAlias.__type_params__


### HELPERS FOR TestParseArg ###


class SameNameTypeParameters[T, D](BaseModel):
    pass


class SelfLoop[S = S]:
    pass


class ThreeStepChain[A = FirstSuccess, B = A, C = B]:
    pass


class ThreeStepLoop[A = C, B = A, C = B]:
    pass


class TwoStepLoop[A = B, B = A]:
    pass


class UnionDefault[A = FirstSuccess | SecondSuccess]:
    pass


OTHER_T, OTHER_D = SameNameTypeParameters.__pydantic_generic_metadata__["parameters"]
SELF_LOOP = SelfLoop.__type_params__[0]
THREE_STEP_CHAIN_END = ThreeStepChain.__type_params__[2]
THREE_STEP_LOOP = ThreeStepLoop.__type_params__[0]
TWO_STEP_LOOP = TwoStepLoop.__type_params__[0]
UNION_DEFAULT = UnionDefault.__type_params__[0]
