from typing import TYPE_CHECKING, Never, NoReturn

from pydantic import BaseModel

from call_contract.forms import ErrorForm, RequestForm, SuccessForm
from tests.helpers import (
    FirstError,
    FirstItem,
    FirstSuccess,
    FixedSuccessRequestForm,
    GenericForm,
    GenericModel,
    NestedGenericForm,
    OptionalFieldForm,
    SecondError,
    SecondItem,
    SecondSharedError,
    SecondSuccess,
    SharedError,
    SharedErrorRequestForm,
    ThirdError,
    TwoParameterForm,
)

if TYPE_CHECKING:
    from tests.helpers import FirstSuccess as TypeCheckingOnlyForm


class LayerOneError(ErrorForm):
    pass


class LayerTwoError(ErrorForm):
    pass


class LayerThreeError(ErrorForm):
    pass


class LayerFourError(ErrorForm):
    pass


class AddsTwoErrorsRequestForm[S: SuccessForm, E: ErrorForm = Never](
    RequestForm[S, E | SecondError | FirstError]
):
    pass


class AddsThirdErrorRequestForm[S: SuccessForm, E: ErrorForm = Never](
    AddsTwoErrorsRequestForm[S, E | ThirdError]
):
    pass


class LayerOneRequestForm[S: SuccessForm, E: ErrorForm = Never](RequestForm[S, E | LayerOneError]):
    pass


class LayerTwoRequestForm[S: SuccessForm, E: ErrorForm = Never](
    LayerOneRequestForm[S, E | LayerTwoError]
):
    pass


class LayerThreeRequestForm[S: SuccessForm, E: ErrorForm = Never](
    LayerTwoRequestForm[S, E | LayerThreeError]
):
    pass


class LayerFourRequestForm[S: SuccessForm, E: ErrorForm = Never](
    LayerThreeRequestForm[S, E | LayerFourError]
):
    pass


class AddsSuccessRequestForm[S: SuccessForm, E: ErrorForm = Never](
    SharedErrorRequestForm[S | SecondSuccess, E]
):
    pass


class SharedBeforeAddedRequestForm[S: SuccessForm, E: ErrorForm = Never](
    SharedErrorRequestForm[S, E | SharedError | SecondSharedError]
):
    pass


class SharedFirstRequestForm[S: SuccessForm, E: ErrorForm = Never](
    SharedErrorRequestForm[S, SharedError | E]
):
    pass


class NonGenericRequestForm(SharedErrorRequestForm[FirstSuccess]):
    pass


class UnionDefaultRequestForm[S: SuccessForm, E: ErrorForm = FirstError | SecondError](
    RequestForm[S, E]
):
    pass


class AllDefaultsRequestForm[
    S: SuccessForm = FirstSuccess,
    E: ErrorForm = FirstError | SecondError,
](RequestForm[S, E]):
    pass


class ChainedDefaultsRequestForm[E1: ErrorForm = FirstError, E2: ErrorForm = E1](
    RequestForm[FirstSuccess, E1 | E2 | SecondError]
):
    pass


class GenericFormDefaultRequestForm[S: SuccessForm = GenericForm[FirstItem]](RequestForm[S]):
    pass


class NoReturnDefaultRequestForm[S: SuccessForm, E: ErrorForm = NoReturn](
    RequestForm[S, E | SharedError]
):
    pass


class BareMiddleRequestForm(FixedSuccessRequestForm):
    pass


class UnrelatedParameterRequestForm[X, E: ErrorForm = Never](FixedSuccessRequestForm[E]):
    pass


class SelfLoopRequestForm[S: SuccessForm = S](RequestForm[S]):
    pass


class TwoStepLoopRequestForm[S: SuccessForm = P, P: SuccessForm = S](RequestForm[S | P]):
    pass


class ThreeStepLoopRequestForm[A: SuccessForm = C, B: SuccessForm = A, C: SuccessForm = B](
    RequestForm[A | B | C]
):
    pass


class UnionLoopRequestForm[S: SuccessForm = S | FirstSuccess](RequestForm[S]):
    pass


class GenericFormLoopRequestForm[S: SuccessForm = GenericForm[S]](RequestForm[S]):
    pass


class FieldsModel(BaseModel):
    page: int = 1


class GenericModelFirstRequestForm[S: SuccessForm, E: ErrorForm = Never](
    GenericModel[int], SharedErrorRequestForm[S, E]
):
    pass


class GenericModelLastRequestForm[S: SuccessForm, E: ErrorForm = Never](
    SharedErrorRequestForm[S, E], GenericModel[int]
):
    pass


class FieldsModelRequestForm[S: SuccessForm, E: ErrorForm = Never](
    FieldsModel, SharedErrorRequestForm[S, E]
):
    pass


class GenericFormRequestForm[T](RequestForm[GenericForm[T], SharedError]):
    pass


class NestedGenericFormRequestForm[T](RequestForm[NestedGenericForm[T]]):
    pass


class TwoParameterFormRequestForm[A, B](RequestForm[TwoParameterForm[A, B]]):
    pass


class PartlyFilledFormRequestForm[B](RequestForm[TwoParameterForm[FirstItem, B]]):
    pass


class PartlyFilledRepeatRequestForm[B](
    RequestForm[TwoParameterForm[FirstItem, B] | TwoParameterForm[FirstItem, SecondItem]]
):
    pass


class PassThroughRequestForm[S: SuccessForm](RequestForm[S]):
    pass


class OuterGenericFormRequestForm[T](PassThroughRequestForm[GenericForm[T]]):
    pass


class FormOrGenericFormRequestForm[S: SuccessForm](RequestForm[S | GenericForm[S]]):
    pass


class RepeatAfterFillRequestForm[T](RequestForm[GenericForm[T] | GenericForm[FirstItem]]):
    pass


class GenericErrorForm[T](ErrorForm):
    detail: T


class GenericErrorFormRequestForm[T](RequestForm[FirstSuccess, GenericErrorForm[T]]):
    pass


class DefaultedGenericForm[T = FirstItem](SuccessForm):
    items: list[T]


class DefaultItemRequestForm[T = FirstItem](RequestForm[GenericForm[T]]):
    pass


class OptionalFieldFormRequestForm[T](RequestForm[OptionalFieldForm[T]]):
    pass


class MissingDefaultRequestForm[S: SuccessForm = TypeCheckingOnlyForm](RequestForm[S]):
    pass
