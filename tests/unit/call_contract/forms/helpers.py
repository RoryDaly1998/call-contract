from typing import Never, TypeVar

from pydantic import BaseModel

from tests.helpers import NotFound, Ok

T = TypeVar("T")
U = TypeVar("U")
D = TypeVar("D", default=Ok)
FIRST_DEFAULT = TypeVar("FIRST_DEFAULT", default=Ok)
SECOND_DEFAULT = TypeVar("SECOND_DEFAULT", default=NotFound)
NEVER_DEFAULT = TypeVar("NEVER_DEFAULT", default=Never)


class Lookalikes[T, D](BaseModel):
    pass


class SelfLoop[S = S]:
    pass


class TwoStepLoop[A = B, B = A]:
    pass


class ThreeStepLoop[A = C, B = A, C = B]:
    pass


class TwoStepChain[A = Ok, B = A]:
    pass


class ThreeStepChain[A = Ok, B = A, C = B]:
    pass


SELF_LOOP = SelfLoop.__type_params__[0]
TWO_STEP_LOOP = TwoStepLoop.__type_params__[0]
THREE_STEP_LOOP = ThreeStepLoop.__type_params__[0]
TWO_STEP_CHAIN_END = TwoStepChain.__type_params__[1]
THREE_STEP_CHAIN_END = ThreeStepChain.__type_params__[2]
T_LOOKALIKE, D_LOOKALIKE = Lookalikes.__pydantic_generic_metadata__["parameters"]
