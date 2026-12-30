from collections.abc import Callable
from types import NoneType
from typing import TYPE_CHECKING, Annotated, Never, NoReturn, TypedDict

from pydantic import BaseModel

from call_contract.forms import ErrorForm, RequestForm, SuccessForm
from tests.helpers import (
    ALIAS_PARAMETER,
    DEFAULT_ALIAS_PARAMETER,
    AllDefaultsAlias,
    FirstError,
    FirstItem,
    FirstSuccess,
    FixedSuccessRequestForm,
    FormEqualToOtherClasses,
    GenericClass,
    GenericForm,
    GenericFormSubclass,
    GenericModel,
    OneParameterAlias,
    OptionalFieldForm,
    PlainClass,
    PydanticRecursiveRef,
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
type MissingDefaultAlias[A = TypeCheckingOnlyForm] = A
type NeverAlias = Never
type SuccessAlias[A] = A | SecondSuccess
type UndeclaredParameterAlias = UNDECLARED_PARAMETER | FirstError


class AliasInFormRequestForm[T](RequestForm[GenericForm[ItemAlias[T]]]):
    pass


class DefaultedGenericForm[T = FirstItem](SuccessForm):
    items: list[T]


class EarlierParameterInFormRequestForm[T, S: SuccessForm = GenericForm[T]](RequestForm[S]):
    pass


class FieldsModel(BaseModel):
    page: int = 1


class FormItemRequestForm[T](RequestForm[GenericForm[OptionalFieldForm[T]]]):
    pass


class GenericErrorForm[T](ErrorForm):
    detail: T


class GenericErrorFormRequestForm[T](RequestForm[FirstSuccess, GenericErrorForm[T]]):
    pass


class GenericFormRequestForm[T](RequestForm[GenericForm[T], SharedError]):
    pass


class ListItemRequestForm[T](RequestForm[GenericForm[list[T]]]):
    pass


class ListValueRequestForm[T](GenericFormRequestForm[list[T]]):
    pass


class LoopInsideFormRequestForm[T = GenericForm[T]](RequestForm[GenericForm[T]]):
    pass


class MissingDefaultRequestForm[S: SuccessForm = TypeCheckingOnlyForm](RequestForm[S]):
    pass


class NestedNoneUnionRequestForm[T](RequestForm[OptionalFieldForm[list[T | None]]]):
    pass


class OptionalFieldFormRequestForm[T](RequestForm[OptionalFieldForm[T]]):
    pass


class SelfLoopRequestForm[S: SuccessForm = S](RequestForm[S]):
    pass


class TwoParameterFormRequestForm[A, B](RequestForm[TwoParameterForm[A, B]]):
    pass


class UndeclaredParameterRequestForm[E: ErrorForm](
    RequestForm[FirstSuccess, UndeclaredParameterAlias]
):
    pass


class UnusedLoopRequestForm[S: SuccessForm = FirstSuccess, X = X](RequestForm[S]):
    pass


(UNDECLARED_PARAMETER,) = UndeclaredParameterRequestForm.__pydantic_generic_metadata__["parameters"]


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


class OtherRequestForms:
    class RequestForm[S: SuccessForm, E: ErrorForm = Never](RequestForm[S, E | SharedError]):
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


class NeverInDefaultRequestForm[E: ErrorForm = FirstError | Never](RequestForm[FirstSuccess, E]):
    pass


class NoReturnDefaultRequestForm[S: SuccessForm, E: ErrorForm = NoReturn](
    RequestForm[S, E | SharedError]
):
    pass


class OuterDefaultsRequestForm[
    S: SuccessForm = SecondSuccess,
    E: ErrorForm = SharedError,
](AllDefaultsRequestForm[S, E]):
    pass


class PlaceholderNameDefaultRequestForm[S: SuccessForm = PydanticRecursiveRef](RequestForm[S]):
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


class UnionNamingParameterRequestForm[E1: ErrorForm = FirstError, E2: ErrorForm = SecondError | E1](
    RequestForm[FirstSuccess, E2]
):
    pass


class UnrelatedParameterRequestForm[X, E: ErrorForm = Never](FixedSuccessRequestForm[E]):
    pass


### HELPERS FOR TestGetFormsOtherBases ###


class DefaultFromOuterRequestForm[E: ErrorForm = OUTER_PARAMETER](
    RequestForm[FirstSuccess, E | SharedError]
):
    pass


class BareBaseRequestForm[X](GenericModel[X], DefaultFromOuterRequestForm):
    pass


class DefaultedGenericModel[T = ThirdError](BaseModel):
    cursor: T | None = None


class DefaultErrorRequestForm[E: ErrorForm = FirstError](
    RequestForm[FirstSuccess, E | SharedError]
):
    pass


class FieldsModelRequestForm[S: SuccessForm, E: ErrorForm = Never](
    FieldsModel, SharedErrorRequestForm[S, E]
):
    pass


class GenericClassRequestForm[S: SuccessForm, E: ErrorForm = Never](
    GenericClass[E], SharedErrorRequestForm[S, E]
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


class OuterParameterRequestForm[A: ErrorForm = FirstError](BareBaseRequestForm[int]):
    pass


class PlainClassRequestForm[S: SuccessForm, E: ErrorForm = Never](
    PlainClass, SharedErrorRequestForm[S, E]
):
    pass


class SameNameBareBaseRequestForm[E: ErrorForm](GenericModel[E], DefaultErrorRequestForm):
    pass


class SharedParameterRequestForm[S: SuccessForm, E: ErrorForm](
    GenericModel[E], SharedErrorRequestForm[S, E]
):
    pass


(OUTER_PARAMETER,) = OuterParameterRequestForm.__pydantic_generic_metadata__["parameters"]


### HELPERS FOR TestGetFormsGenericForms ###


class BareFormDefaultRequestForm[T: SuccessForm = DefaultedGenericForm](RequestForm[T]):
    pass


class BareFormSubclass(DefaultedGenericForm):
    pass


class BothSlotsRequestForm[T](RequestForm[GenericForm[T], GenericErrorForm[T]]):
    pass


class CallableDefaultRequestForm[T = Callable[[FirstItem], int]](RequestForm[OptionalFieldForm[T]]):
    pass


class ChainedDefaultsForm[A = FirstItem, B = A](SuccessForm):
    first: A
    second: B


class DefaultedFormRequestForm[T](RequestForm[DefaultedGenericForm[T]]):
    pass


class DefaultItemRequestForm[T = FirstItem](RequestForm[GenericForm[T]]):
    pass


class DictValueRequestForm[A, B](GenericFormRequestForm[dict[B, A]]):
    pass


class EarlierDefaultForm[A, B = A](SuccessForm):
    first: A
    second: B


class EarlierDefaultFormRequestForm[T](RequestForm[EarlierDefaultForm[T]]):
    pass


class EqualToOtherClassesRequestForm[T](RequestForm[FormEqualToOtherClasses[T]]):
    pass


class FilledFormSubclass(GenericForm[FirstItem]):
    pass


class FormOrGenericFormRequestForm[S: SuccessForm](RequestForm[S | GenericForm[S]]):
    pass


class GenericFormDefaultRequestForm[
    T = FirstItem,
    S: SuccessForm = GenericForm[T] | SecondSuccess,
](RequestForm[S]):
    pass


class GenericFormSubclassRequestForm[T](RequestForm[GenericFormSubclass[T]]):
    pass


class GenericItem[T](TypedDict):
    value: T


class GenericItemValueRequestForm[T](GenericFormRequestForm[GenericItem[T]]):
    pass


class ItemInUnionRequestForm[T](RequestForm[GenericForm[T | SecondItem]]):
    pass


class ListDefaultRequestForm[A = FirstItem, B = list[A]](RequestForm[GenericForm[B]]):
    pass


class NestedValueRequestForm[T](GenericFormRequestForm[dict[str, list[OptionalFieldForm[T]]]]):
    pass


class PassThroughRequestForm[S: SuccessForm](RequestForm[S]):
    pass


class OuterGenericFormRequestForm[T](PassThroughRequestForm[GenericForm[T]]):
    pass


class OuterListValueRequestForm[T](ListValueRequestForm[list[T]]):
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


class NestedNoneRepeatRequestForm[T](
    RequestForm[OptionalFieldForm[list[T | None]] | OptionalFieldForm[list[None]]]
):
    pass


class NoneDefaultInsideListRequestForm[T = None](RequestForm[GenericForm[list[T]]]):
    pass


class NoneDefaultRequestForm[T = None](RequestForm[OptionalFieldForm[T]]):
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
type AliasOfOneAlias = ErrorAlias
type AliasOfSameNameAlias = SameNameAliases.ErrorAlias | SecondSharedError
type NeverAndNoReturnAlias = Never | FirstError | NoReturn
type NoReturnAlias = NoReturn
type RepeatingAlias = ErrorAlias | AliasOfAlias


class AliasDefaultRequestForm[E: ErrorForm = ThirdError | ErrorAlias](
    RequestForm[FirstSuccess, E | SharedError]
):
    pass


class AliasInBracketsRequestForm[E: ErrorForm = Never](RequestForm[FirstSuccess, E | AliasOfAlias]):
    pass


class SameNameAliases:
    type ErrorAlias = AliasOfAlias | SharedError


### HELPERS FOR TestGetFormsAliasParameters ###


type AliasOfSameNameParameterAlias[A] = A | SameNameParameterAlias
type AliasOfUndeclaredDefaultAlias = UndeclaredDefaultAlias[SharedError] | ThirdError
type EarlierDefaultAlias[A, B = OneParameterAlias[A]] = B | ThirdError
type NeverDefaultAlias[A = Never] = A | SharedError
type OuterAlias[A] = TwoParameterAlias[A, SecondError] | ThirdError
type ReorderedUnionAlias[A] = A | SharedError
type SameNameParameterAlias = SAME_NAME_PARAMETER | SharedError
type SecondOrderAlias = ReorderedUnionAlias[SecondError | FirstError]
type SwappedAlias[A, B] = TwoParameterAlias[B, A]
type ThreeParameterAlias[A, B, C] = SharedError | C | A | B | SecondSharedError
type UndeclaredDefaultAlias[A] = A | UNDECLARED_DEFAULT_PARAMETER
type UndeclaredInOtherBaseAlias = UNDECLARED_IN_OTHER_BASE_PARAMETER | SecondSharedError
type UnusedFirstParameterAlias[A, B] = B
type UnusedMissingDefaultAlias[A = TypeCheckingOnlyForm] = FirstError
type UnusedParameterAlias[A] = FirstError


class AliasParameterRequestForm(
    RequestForm[FirstSuccess, ALIAS_PARAMETER | OneParameterAlias[FirstError]]
):
    pass


class AliasRequestForm[S: SuccessForm, E: ErrorForm = Never](RequestForm[S, OneParameterAlias[E]]):
    pass


class DeclaredInDefaultRequestForm[E: ErrorForm = FirstError, F = OneParameterAlias[E]](
    RequestForm[FirstSuccess, F]
):
    pass


class DefaultAliasParameterRequestForm(
    RequestForm[FirstSuccess, DEFAULT_ALIAS_PARAMETER | AllDefaultsAlias]
):
    pass


_, DEFAULTED_PARAMETER = DefaultedAlias.__type_params__


class DefaultedAliasParameterRequestForm(
    RequestForm[FirstSuccess, DEFAULTED_PARAMETER | DefaultedAlias[FirstError]]
):
    pass


class FirstOrderRequest(RequestForm[FirstSuccess, ReorderedUnionAlias[FirstError | SecondError]]):
    pass


class InnerAliasDefaultRequestForm[E: ErrorForm = FirstError, F = INNER_ALIAS](
    RequestForm[FirstSuccess, F]
):
    type InnerAlias = E | SharedError


class SameNameAsAliasParameterRequestForm[A: ErrorForm](
    RequestForm[FirstSuccess, A | AllDefaultsAlias]
):
    pass


class SameNameParameterInAliasRequestForm[A: ErrorForm](
    RequestForm[FirstSuccess, AliasOfSameNameParameterAlias[FirstError]]
):
    pass


class SecondOrderRequest(RequestForm[FirstSuccess, ReorderedUnionAlias[SecondError | FirstError]]):
    pass


class UndeclaredDefaultRequestForm[E: ErrorForm = SecondError](
    RequestForm[FirstSuccess, E | AliasOfUndeclaredDefaultAlias]
):
    pass


class UndeclaredInOtherBaseRequestForm[E: ErrorForm](
    SharedErrorRequestForm[FirstSuccess, UndeclaredInOtherBaseAlias]
):
    pass


INNER_ALIAS = vars(InnerAliasDefaultRequestForm)["InnerAlias"]
(SAME_NAME_PARAMETER,) = SameNameParameterInAliasRequestForm.__pydantic_generic_metadata__[
    "parameters"
]
(UNDECLARED_DEFAULT_PARAMETER,) = UndeclaredDefaultRequestForm.__pydantic_generic_metadata__[
    "parameters"
]
(UNDECLARED_IN_OTHER_BASE_PARAMETER,) = (
    UndeclaredInOtherBaseRequestForm.__pydantic_generic_metadata__["parameters"]
)


### HELPERS FOR TestGetFormsAliasesWithGenericForms ###


type AliasInFormInAlias[I] = GenericFormAlias[ItemAlias[I]]
type AliasOfFormWithAlias[I] = GenericForm[ItemAlias[I]]
type BareFormBesideParameterAlias[T] = GenericForm[T] | DefaultedGenericForm
type DefaultedGenericFormAlias = DefaultedGenericForm
type FormDefaultAlias[I = FirstItem, A = GenericForm[I]] = A | SecondSuccess
type GenericErrorFormAlias[I] = GenericErrorForm[I] | SharedError
type ItemsAlias = FirstItem | SecondItem
type ListAlias[I] = list[I]
type NoneAlias[I] = I | None
type NoneUnionFormAlias[I] = OptionalFieldForm[I | None]
type PartlyFilledFormAlias[A, B] = ThreeParameterForm[B, FirstItem, A]
type RecursiveItemAlias = FirstItem | list[RecursiveItemAlias]
type SeveralFormsAlias[A, B] = (
    GenericForm[A] | SecondSuccess | GenericForm[list[B]] | GenericForm[OptionalFieldForm[B]]
)
type UndeclaredItemAlias = GenericForm[UNDECLARED_ITEM_PARAMETER] | SecondSuccess


class AliasDefaultItemRequestForm[T = ItemAlias[FirstItem]](RequestForm[GenericForm[T]]):
    pass


class AliasInFormInAliasRequestForm[T](RequestForm[AliasInFormInAlias[T]]):
    pass


class AliasInFormInAliasValueRequestForm[T](RequestForm[SuccessAlias[GenericForm[ItemAlias[T]]]]):
    pass


class AliasInListValueRequestForm[T](GenericFormRequestForm[list[ItemAlias[T]]]):
    pass


class AliasInTwoParameterFormRequestForm[T](RequestForm[TwoParameterForm[ItemsAlias, T]]):
    pass


class AliasOfListValueRequestForm[T](GenericFormRequestForm[ListAlias[T]]):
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


class UndeclaredItemRequestForm[T](RequestForm[GenericForm[T] | UndeclaredItemAlias]):
    pass


(UNDECLARED_ITEM_PARAMETER,) = UndeclaredItemRequestForm.__pydantic_generic_metadata__["parameters"]


### HELPERS FOR TestGetFormsValuesThatAreNotForms ###


type AliasOfNone = None
type StringAlias = "FirstError"
type UnhashableAlias = list[Annotated[FirstError, {"x": 1}]]
type WrittenOutAlias = GenericForm[WrittenOutAlias]


class AnnotatedParameterRequestForm[E](RequestForm[FirstSuccess, Annotated[E, {"x": 1}]]):
    pass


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


### HELPERS FOR TestGetFormsErrors ###


type BareFormWithParameterAlias[T] = GenericForm
type BareGenericFormAlias = GenericForm
type GrowingLoopAlias[A] = GrowingLoopAlias[A | FirstError] | SecondError
type LeadsIntoLoopAlias = SelfLoopAlias | ThirdError
type MissingAlias = TypeCheckingOnlyForm | FirstSuccess
type MissingWithParameterAlias[A] = TypeCheckingOnlyForm | A
type OtherStepLoopAlias = TwoStepLoopAlias | SecondError
type SecondStepLoopAlias = ThirdStepLoopAlias | SecondError
type SelfLoopAlias = SelfLoopAlias | FirstError
type SelfLoopDefaultAlias[A = A] = A | FirstError
type ThirdStepLoopAlias = ThirdError | ThreeStepLoopAlias
type ThreeStepLoopAlias = SecondStepLoopAlias | FirstError
type TooManyValuesInsideAlias[A] = OneParameterAlias[A, A]
type TooManyValuesLoopAlias[A] = TooManyValuesLoopAlias[A, A] | FirstError
type TwoParameterFormAlias[A, B] = TwoParameterForm[A, B]
type TwoStepLoopAlias = OtherStepLoopAlias | FirstError


class AliasLoopDefaultRequestForm[S: SuccessForm = SelfLoopAlias](RequestForm[S]):
    pass


class AliasParameterLeftOutRequestForm(
    RequestForm[FirstSuccess, ALIAS_PARAMETER | OneParameterAlias]
):
    pass


class GenericFormLoopRequestForm[S: SuccessForm = GenericForm[S]](RequestForm[S]):
    pass


class LeadsIntoLoopRequestForm[P: SuccessForm = P, S: SuccessForm = P](RequestForm[S]):
    pass


class ListLoopRequestForm[S = list[S]](RequestForm[S]):
    pass


class LoopInsideAliasBracketsRequestForm[T = SuccessAlias[GenericForm[T]]](
    RequestForm[GenericForm[T]]
):
    pass


class LoopInsideCallableRequestForm[T = Callable[[FirstItem, GenericForm[T]], int]](
    RequestForm[GenericForm[T]]
):
    pass


class LoopInsideListRequestForm[T = dict[str, list[GenericForm[T]]]](RequestForm[GenericForm[T]]):
    pass


class LoopInsideOtherFormRequestForm[T = TwoParameterForm[FirstItem, GenericForm[T]]](
    RequestForm[GenericForm[T]]
):
    pass


class LoopInsideTwoFormsRequestForm[A = GenericForm[B], B = GenericForm[A]](
    RequestForm[GenericForm[A]]
):
    pass


class LoopInsideUnionRequestForm[T = GenericForm[T] | FirstSuccess](RequestForm[GenericForm[T]]):
    pass


class LoopThenUnfilledRequestForm[E: ErrorForm, S: SuccessForm = S](RequestForm[S, E]):
    pass


class LoopThroughAliasRequestForm[S: SuccessForm = SuccessAlias[S]](RequestForm[S]):
    pass


class MissingDefaultForm[T = TypeCheckingOnlyForm](SuccessForm):
    pass


class PlainClassBareRequestForm(PlainClass, RequestForm):
    pass


class SelfLoopForm[T = T](SuccessForm):
    pass


class SeveralBareBasesRequestForm(PlainClassBareRequestForm):
    pass


class ThreeStepLoopRequestForm[A: SuccessForm = C, B: SuccessForm = A, C: SuccessForm = B](
    RequestForm[A | B | C]
):
    pass


class TwoStepLoopRequestForm[S: SuccessForm = P, P: SuccessForm = S](RequestForm[S | P]):
    pass


class UnfilledDefaultRequestForm[A: SuccessForm, B: SuccessForm = A](RequestForm[B]):
    pass


class UnfilledFormSubclass(GenericForm):
    pass


class UnfilledInnerAliasDefaultRequestForm[E: ErrorForm, F = UNFILLED_INNER_ALIAS](
    RequestForm[FirstSuccess, F]
):
    type InnerAlias = E | SharedError


class UnfilledThenLoopRequestForm[S: SuccessForm, E: ErrorForm = E](RequestForm[S, E]):
    pass


class UnionLoopRequestForm[S: SuccessForm = S | FirstSuccess](RequestForm[S]):
    pass


def define_request_form_with_looping_default_inside_list[T = GenericForm[list[T]]]():
    return RequestForm[GenericForm[list[T]]]


def define_request_form_with_looping_field():
    class LoopingFieldRequestForm[X = X](RequestForm[FirstSuccess]):
        body: X


_, LOOP_PARAMETER, _ = ThreeStepLoopRequestForm.__pydantic_generic_metadata__["parameters"]
UNFILLED_INNER_ALIAS = vars(UnfilledInnerAliasDefaultRequestForm)["InnerAlias"]
