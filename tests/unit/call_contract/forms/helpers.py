from types import GenericAlias, NoneType
from typing import Never

from pydantic import BaseModel

from call_contract.forms import ErrorForm, RequestForm, SuccessForm
from tests.helpers import (
    AllDefaultsAlias,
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


class EqualToOtherClasses(type(BaseModel)):
    def __eq__(cls, other):
        return cls is other or other is BaseModel or other is NoneType

    __hash__ = type.__hash__


class FormEqualToOtherClasses[T](SuccessForm, metaclass=EqualToOtherClasses):
    value: T | None = None


class FormWithInheritedParameter(GenericForm):
    pass


### HELPERS FOR TestHoldsPlaceholder ###


type PlaceholderAlias = PLACEHOLDER


class LoopingDefaultRequestForm[T = GenericForm[T]](RequestForm[GenericForm[T]]):
    pass


PLACEHOLDER = LoopingDefaultRequestForm.__pydantic_generic_metadata__["parameters"][0].__default__


### HELPERS FOR TestParseAlias ###


class OtherAliases:
    type PlainAlias = FirstError


def fill_alias(alias, *values):
    return GenericAlias(alias, values)


(DEFAULT_ALIAS_PARAMETER,) = AllDefaultsAlias.__type_params__
FIRST_ALIAS_PARAMETER, SECOND_ALIAS_PARAMETER = TwoParameterAlias.__type_params__


### HELPERS FOR TestParseArg ###


class EarlierParameterDefault[A, B = A]:
    pass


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


EARLIER_PARAMETER, EARLIER_PARAMETER_DEFAULT = EarlierParameterDefault.__type_params__
OTHER_T, OTHER_D = SameNameTypeParameters.__pydantic_generic_metadata__["parameters"]
SELF_LOOP = SelfLoop.__type_params__[0]
THREE_STEP_CHAIN_END = ThreeStepChain.__type_params__[2]
THREE_STEP_LOOP = ThreeStepLoop.__type_params__[0]
TWO_STEP_LOOP = TwoStepLoop.__type_params__[0]
UNION_DEFAULT = UnionDefault.__type_params__[0]
