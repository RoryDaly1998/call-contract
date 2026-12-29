from types import NoneType
from typing import TYPE_CHECKING, Annotated, Never, NoReturn

from pydantic import BaseModel

from call_contract.forms import ErrorForm, RequestForm, SuccessForm
from tests.helpers import (
    FirstError,
    FirstItem,
    FirstSuccess,
    FixedSuccessRequestForm,
    GenericForm,
    GenericModel,
    OneParameterAlias,
    OptionalFieldForm,
    PlainClass,
    SecondError,
    SecondItem,
    SecondSharedError,
    SecondSuccess,
    SelfContainingForm,
    SharedError,
    SharedErrorRequestForm,
    ThirdError,
    ThreeParameterForm,
    TwoParameterAlias,
    TwoParameterForm,
)

if TYPE_CHECKING:
    from tests.helpers import FirstSuccess as TypeCheckingOnlyForm


################################
### HELPERS FOR test_read.py ###
################################


type DefaultedAlias[A, B = SecondError] = A | B
type DefaultLoopAlias[A = DefaultLoopAlias] = A | FirstError
type ErrorAlias = FirstError | SecondError
type GenericFormAlias[I] = GenericForm[I] | SecondSuccess
type ItemAlias[I] = I | SecondItem
type NeverAlias = Never
type SuccessAlias[A] = A | SecondSuccess


class AliasInFormRequestForm[T](RequestForm[GenericForm[ItemAlias[T]]]):
    pass


class DefaultedGenericForm[T = FirstItem](SuccessForm):
    items: list[T]


class EarlierParameterInFormRequestForm[T, S: SuccessForm = GenericForm[T]](RequestForm[S]):
    pass


class FormItemRequestForm[T](RequestForm[GenericForm[OptionalFieldForm[T]]]):
    pass


class GenericErrorForm[T](ErrorForm):
    detail: T


class GenericFormRequestForm[T](RequestForm[GenericForm[T], SharedError]):
    pass


class ListItemRequestForm[T](RequestForm[GenericForm[list[T]]]):
    pass


class MissingDefaultRequestForm[S: SuccessForm = TypeCheckingOnlyForm](RequestForm[S]):
    pass


class OptionalFieldFormRequestForm[T](RequestForm[OptionalFieldForm[T]]):
    pass


class SelfLoopRequestForm[S: SuccessForm = S](RequestForm[S]):
    pass


class TwoParameterFormRequestForm[A, B](RequestForm[TwoParameterForm[A, B]]):
    pass


class UnusedLoopRequestForm[S: SuccessForm = FirstSuccess, X = X](RequestForm[S]):
    pass


### HELPERS FOR TestGetFormsPlainRequests ###


class SubclassForm(FirstSuccess):
    pass


class SuccessAndErrorForm(SuccessForm, ErrorForm):
    pass


### HELPERS FOR TestGetFormsStackedBases ###


class AddsSuccessRequestForm[S: SuccessForm, E: ErrorForm = Never](
    SharedErrorRequestForm[S | SecondSuccess, E]
):
    pass


class AddsTwoErrorsRequestForm[S: SuccessForm, E: ErrorForm = Never](
    RequestForm[S, E | SecondError | FirstError]
):
    pass


class AddsThirdErrorRequestForm[S: SuccessForm, E: ErrorForm = Never](
    AddsTwoErrorsRequestForm[S, E | ThirdError]
):
    pass


class FieldsRequestForm[S: SuccessForm, E: ErrorForm = Never](SharedErrorRequestForm[S, E]):
    page: int = 1


class NonGenericRequestForm(SharedErrorRequestForm[FirstSuccess]):
    pass


class RequestWithFields(FieldsRequestForm[FirstSuccess, FirstError]):
    title: str


class SameNameParameterRequestForm[E: ErrorForm = Never](NonGenericRequestForm):
    pass


class SharedBeforeAddedRequestForm[S: SuccessForm, E: ErrorForm = Never](
    SharedErrorRequestForm[S, E | SharedError | SecondSharedError]
):
    pass


class SharedFirstRequestForm[S: SuccessForm, E: ErrorForm = Never](
    SharedErrorRequestForm[S, SharedError | E | SecondSharedError]
):
    pass


### HELPERS FOR TestGetFormsDefaults ###


class AllDefaultsRequestForm[
    S: SuccessForm = FirstSuccess,
    E: ErrorForm = SecondError | FirstError | ThirdError,
](RequestForm[S, E]):
    pass


class BareFormDefaultRequestForm[T: SuccessForm = DefaultedGenericForm](RequestForm[T]):
    pass


class ChainedDefaultsRequestForm[E1: ErrorForm = FirstError, E2: ErrorForm = E1](
    RequestForm[FirstSuccess, E1 | E2 | SecondError]
):
    pass


class FourStepChainRequestForm[
    E1: ErrorForm = FirstError | SecondError,
    E2: ErrorForm = E1,
    E3: ErrorForm = E2,
    E4: ErrorForm = E3,
](RequestForm[FirstSuccess, E4]):
    pass


class GenericFormDefaultRequestForm[
    T = FirstItem,
    S: SuccessForm = GenericForm[T] | SecondSuccess,
](RequestForm[S]):
    pass


class NeverInDefaultRequestForm[E: ErrorForm = FirstError | Never](RequestForm[FirstSuccess, E]):
    pass


class NoneDefaultRequestForm[T = None](RequestForm[OptionalFieldForm[T]]):
    pass


class NoReturnDefaultRequestForm[S: SuccessForm, E: ErrorForm = NoReturn](
    RequestForm[S, E | SharedError]
):
    pass


class SharedDefaultsRequestForm[
    E1: ErrorForm = FirstError,
    E2: ErrorForm = E1,
    E3: ErrorForm = E1,
](RequestForm[FirstSuccess, E2 | SecondError | E3]):
    pass


class UnionDefaultRequestForm[S: SuccessForm, E: ErrorForm = FirstError | SecondError](
    RequestForm[S, E]
):
    pass


class UnrelatedParameterRequestForm[X, E: ErrorForm = Never](FixedSuccessRequestForm[E]):
    pass


### HELPERS FOR TestGetFormsOtherBases ###


class DefaultedGenericModel[T = ThirdError](BaseModel):
    cursor: T | None = None


class FieldsModel(BaseModel):
    page: int = 1


class FieldsModelRequestForm[S: SuccessForm, E: ErrorForm = Never](
    FieldsModel, SharedErrorRequestForm[S, E]
):
    pass


class GenericModelFirstRequestForm[S: SuccessForm, E: ErrorForm = Never](
    GenericModel[ThirdError], SharedErrorRequestForm[S, E]
):
    pass


class GenericModelLastRequestForm[S: SuccessForm, E: ErrorForm = Never](
    SharedErrorRequestForm[S, E], GenericModel[int]
):
    pass


class PlainClassRequestForm[S: SuccessForm, E: ErrorForm = Never](
    PlainClass, SharedErrorRequestForm[S, E]
):
    pass


class SharedParameterRequestForm[S: SuccessForm, E: ErrorForm](
    GenericModel[E], SharedErrorRequestForm[S, E]
):
    pass


### HELPERS FOR TestGetFormsGenericForms ###


class BothSlotsRequestForm[T](RequestForm[GenericForm[T], GenericErrorForm[T]]):
    pass


class EarlierDefaultForm[A, B = A](SuccessForm):
    first: A
    second: B


class EarlierDefaultFormRequestForm[T](RequestForm[EarlierDefaultForm[T]]):
    pass


class FilledFormSubclass(GenericForm[FirstItem]):
    pass


class FormOrGenericFormRequestForm[S: SuccessForm](RequestForm[S | GenericForm[S]]):
    pass


class GenericErrorFormRequestForm[T](RequestForm[FirstSuccess, GenericErrorForm[T]]):
    pass


class GenericFormSubclass[T](GenericForm[T]):
    pass


class GenericFormSubclassRequestForm[T](RequestForm[GenericFormSubclass[T]]):
    pass


class ItemInUnionRequestForm[T](RequestForm[GenericForm[T | SecondItem]]):
    pass


class PassThroughRequestForm[S: SuccessForm](RequestForm[S]):
    pass


class OuterGenericFormRequestForm[T](PassThroughRequestForm[GenericForm[T]]):
    pass


class PartlyFilledFormRequestForm[B](RequestForm[ThreeParameterForm[FirstItem, B, int]]):
    pass


class PartlyFilledRepeatRequestForm[B](
    RequestForm[TwoParameterForm[FirstItem, B] | TwoParameterForm[FirstItem, SecondItem]]
):
    pass


class RepeatAfterFillRequestForm[T](RequestForm[GenericForm[T] | GenericForm[FirstItem]]):
    pass


class SameParameterTwiceRequestForm[T](RequestForm[TwoParameterForm[T, T]]):
    pass


class SelfContainingFormRequestForm[T](RequestForm[SelfContainingForm[T]]):
    pass


class ThreeParameterFormRequestForm[A, B, C](RequestForm[ThreeParameterForm[C, A, B]]):
    pass


class TwoGenericFormsRequestForm[A, B](RequestForm[GenericForm[A] | GenericForm[B]]):
    pass


### HELPERS FOR TestGetFormsNoneInGenericForms ###


type NoneAlias[I] = I | None


class NestedNoneRepeatRequestForm[T](
    RequestForm[OptionalFieldForm[list[T | None]] | OptionalFieldForm[list[None]]]
):
    pass


class NestedNoneUnionRequestForm[T](RequestForm[OptionalFieldForm[list[T | None]]]):
    pass


class NoneFixedRequestForm[C](RequestForm[ThreeParameterForm[None, NoneType, C]]):
    pass


class NoneRepeatRequestForm[T](RequestForm[OptionalFieldForm[T | None] | OptionalFieldForm[None]]):
    pass


class NoneUnionInEverySlotRequestForm[A, B](
    RequestForm[TwoParameterForm[A | None, B | None], GenericErrorForm[A | None]]
):
    pass


class NoneUnionInsideFormRequestForm[T](RequestForm[GenericForm[OptionalFieldForm[T | None]]]):
    pass


class NoneUnionRequestForm[T](RequestForm[OptionalFieldForm[T | None]]):
    pass


### HELPERS FOR TestGetFormsAliases ###


type AliasOfAlias = ThirdError | ErrorAlias
type AliasOfSameNameAlias = SameNameAliases.ErrorAlias | SecondSharedError
type NeverInUnionAlias = Never | FirstError
type NoReturnAlias = NoReturn
type RepeatingAlias = ErrorAlias | AliasOfAlias


class AliasDefaultRequestForm[E: ErrorForm = ThirdError | ErrorAlias](
    RequestForm[FirstSuccess, E | SharedError]
):
    pass


class SameNameAliases:
    type ErrorAlias = AliasOfAlias | SharedError


### HELPERS FOR TestGetFormsAliasParameters ###


type AllDefaultsAlias[A = FirstError] = A | SharedError
type EarlierDefaultAlias[A, B = OneParameterAlias[A]] = B | ThirdError
type NeverDefaultAlias[A = Never] = A | SharedError
type OuterAlias[A] = TwoParameterAlias[A, SecondError] | ThirdError
type SwappedAlias[A, B] = TwoParameterAlias[B, A]
type ThreeParameterAlias[A, B, C] = SharedError | C | A | B | SecondSharedError
type UnusedParameterAlias[A] = FirstError


class AliasRequestForm[S: SuccessForm, E: ErrorForm = Never](RequestForm[S, OneParameterAlias[E]]):
    pass


### HELPERS FOR TestGetFormsAliasesWithGenericForms ###


type AliasInFormInAlias[I] = GenericFormAlias[ItemAlias[I]]
type DefaultedGenericFormAlias = DefaultedGenericForm
type FormDefaultAlias[I = FirstItem, A = GenericForm[I]] = A | SecondSuccess
type GenericErrorFormAlias[I] = GenericErrorForm[I] | SharedError
type ItemsAlias = FirstItem | SecondItem
type PartlyFilledFormAlias[A, B] = ThreeParameterForm[B, FirstItem, A]
type RecursiveItemAlias = FirstItem | list[RecursiveItemAlias]
type SeveralFormsAlias[A, B] = (
    GenericForm[A] | SecondSuccess | GenericForm[list[B]] | GenericForm[OptionalFieldForm[B]]
)


class AliasDefaultItemRequestForm[T = ItemAlias[FirstItem]](RequestForm[GenericForm[T]]):
    pass


class AliasInFormInAliasRequestForm[T](RequestForm[AliasInFormInAlias[T]]):
    pass


class AliasInFormInAliasValueRequestForm[T](RequestForm[SuccessAlias[GenericForm[ItemAlias[T]]]]):
    pass


class AliasInTwoParameterFormRequestForm[T](RequestForm[TwoParameterForm[ItemsAlias, T]]):
    pass


class EveryFeatureRequestForm[T, E: ErrorForm = ErrorAlias](
    GenericModel[int], RequestForm[GenericFormAlias[T], OneParameterAlias[E] | GenericErrorForm[T]]
):
    pass


class EveryFeatureLayerRequestForm[T = FirstItem, E: ErrorForm = Never](
    EveryFeatureRequestForm[ItemAlias[T], E | ThirdError]
):
    pass


class RepeatThroughAliasRequestForm[T](RequestForm[GenericFormAlias[T] | GenericForm[FirstItem]]):
    pass


### HELPERS FOR TestGetFormsFormValidation ###


type FormInsideItselfAlias = GenericForm[FormInsideItselfAlias]


### HELPERS FOR TestGetFormsValuesThatAreNotForms ###


type AliasOfNone = None
type StringAlias = "FirstError"
type UnhashableAlias = list[Annotated[FirstError, {"x": 1}]]


class GenericModelRequestForm[T](RequestForm[GenericModel[T]]):
    pass


class ListOfParameterRequestForm[T](RequestForm[list[T]]):
    pass


class ListRepeatRequestForm[E](RequestForm[FirstSuccess, E | list[FirstError]]):
    pass


class StringDefaultRequestForm[S: SuccessForm = "FirstSuccess"](RequestForm[S]):
    pass


class UnhashableDefaultRequestForm[E: ErrorForm = Annotated[FirstError, {"x": 1}]](
    RequestForm[FirstSuccess, E]
):
    pass


(LIST_PARAMETER,) = ListOfParameterRequestForm.__pydantic_generic_metadata__["parameters"]


### HELPERS FOR TestGetFormsErrors ###


type BareGenericFormAlias = GenericForm
type GrowingLoopAlias[A] = GrowingLoopAlias[A | FirstError] | SecondError
type LeadsIntoLoopAlias = SelfLoopAlias | ThirdError
type MissingAlias = TypeCheckingOnlyForm | FirstSuccess
type OtherStepLoopAlias = TwoStepLoopAlias | SecondError
type SecondStepLoopAlias = ThirdStepLoopAlias | SecondError
type SelfLoopAlias = SelfLoopAlias | FirstError
type ThirdStepLoopAlias = ThirdError | ThreeStepLoopAlias
type ThreeStepLoopAlias = SecondStepLoopAlias | FirstError
type TooManyValuesInsideAlias[A] = OneParameterAlias[A, A]
type TooManyValuesLoopAlias[A] = TooManyValuesLoopAlias[A, A] | FirstError
type TwoStepLoopAlias = OtherStepLoopAlias | FirstError
type UndeclaredParameterAlias = UNDECLARED_PARAMETER | FirstError


class AliasLoopDefaultRequestForm[S: SuccessForm = SelfLoopAlias](RequestForm[S]):
    pass


class GenericFormLoopRequestForm[S: SuccessForm = GenericForm[S]](RequestForm[S]):
    pass


class LeadsIntoLoopRequestForm[P: SuccessForm = P, S: SuccessForm = P](RequestForm[S]):
    pass


class LoopThenUnfilledRequestForm[E: ErrorForm, S: SuccessForm = S](RequestForm[S, E]):
    pass


class LoopThroughAliasRequestForm[S: SuccessForm = SuccessAlias[S]](RequestForm[S]):
    pass


class PlainClassBareRequestForm(PlainClass, RequestForm):
    pass


class SeveralBareBasesRequestForm(PlainClassBareRequestForm):
    pass


class ThreeStepLoopRequestForm[A: SuccessForm = C, B: SuccessForm = A, C: SuccessForm = B](
    RequestForm[A | B | C]
):
    pass


class TwoStepLoopRequestForm[S: SuccessForm = P, P: SuccessForm = S](RequestForm[S | P]):
    pass


class UndeclaredParameterRequestForm[E: ErrorForm](
    RequestForm[FirstSuccess, UndeclaredParameterAlias]
):
    pass


class UnfilledDefaultRequestForm[A: SuccessForm, B: SuccessForm = A](RequestForm[B]):
    pass


class UnfilledThenLoopRequestForm[S: SuccessForm, E: ErrorForm = E](RequestForm[S, E]):
    pass


class UnionLoopRequestForm[S: SuccessForm = S | FirstSuccess](RequestForm[S]):
    pass


def define_request_form_with_looping_field():
    class LoopingFieldRequestForm[X = X](RequestForm[FirstSuccess]):
        body: X


FIRST_LOOP_PARAMETER, SECOND_LOOP_PARAMETER, THIRD_LOOP_PARAMETER = (
    ThreeStepLoopRequestForm.__pydantic_generic_metadata__["parameters"]
)
(UNDECLARED_PARAMETER,) = UndeclaredParameterRequestForm.__pydantic_generic_metadata__["parameters"]
