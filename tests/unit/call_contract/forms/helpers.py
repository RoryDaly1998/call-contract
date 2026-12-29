from types import GenericAlias
from typing import Never

from pydantic import BaseModel

from tests.helpers import (
    AllDefaultsAlias,
    FirstError,
    FirstSuccess,
    PlainAlias,
    SharedErrorRequestForm,
    TwoParameterAlias,
)

################################
### HELPERS FOR test_read.py ###
################################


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


T, U, D, ERROR_DEFAULT, NEVER_DEFAULT, NONE_DEFAULT, ALIAS_DEFAULT = (
    TypeParameters.__pydantic_generic_metadata__["parameters"]
)


### HELPERS FOR TestGetForms ###


SUCCESS_PARAMETER, ERROR_PARAMETER = SharedErrorRequestForm.__pydantic_generic_metadata__[
    "parameters"
]


### HELPERS FOR TestParseAlias ###


class OtherAliases:
    type PlainAlias = FirstError


def fill_alias(alias, *values):
    return GenericAlias(alias, values)


(DEFAULT_ALIAS_PARAMETER,) = AllDefaultsAlias.__type_params__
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


class TwoStepChain[A = FirstSuccess, B = A]:
    pass


class TwoStepLoop[A = B, B = A]:
    pass


OTHER_T, OTHER_D = SameNameTypeParameters.__pydantic_generic_metadata__["parameters"]
SELF_LOOP = SelfLoop.__type_params__[0]
THREE_STEP_CHAIN_END = ThreeStepChain.__type_params__[2]
THREE_STEP_LOOP = ThreeStepLoop.__type_params__[0]
TWO_STEP_CHAIN_END = TwoStepChain.__type_params__[1]
TWO_STEP_LOOP = TwoStepLoop.__type_params__[0]
