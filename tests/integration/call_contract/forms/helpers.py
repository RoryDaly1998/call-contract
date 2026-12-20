from typing import TYPE_CHECKING, Generic, Never, NoReturn, TypeVar

from pydantic import BaseModel

from call_contract.forms import ErrorForm, RequestForm, SuccessForm
from tests.helpers import (
    ApiError,
    GitHubError,
    GitHubRequestForm,
    Issue,
    NotFound,
    Ok,
    OkRequestForm,
    Opt,
    Pages,
    Paginated,
    Pair,
    Pending,
    RateLimited,
    SearchResults,
    TimeOut,
    User,
)

if TYPE_CHECKING:
    from tests.helpers import Ok as TypeCheckingOnlyForm


class LayerOneError(ErrorForm):
    pass


class LayerTwoError(ErrorForm):
    pass


class LayerThreeError(ErrorForm):
    pass


class LayerFourError(ErrorForm):
    pass


class TimeOutRequestForm[S: SuccessForm, E: ErrorForm = Never](
    RequestForm[S, E | TimeOut | NotFound]
):
    pass


class RateLimitedRequestForm[S: SuccessForm, E: ErrorForm = Never](
    TimeOutRequestForm[S, E | RateLimited]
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


class PendingRequestForm[S: SuccessForm, E: ErrorForm = Never](GitHubRequestForm[S | Pending, E]):
    pass


class SharedFirstRequestForm[S: SuccessForm, E: ErrorForm = Never](
    GitHubRequestForm[S, GitHubError | E]
):
    pass


class OkGitHubRequestForm(GitHubRequestForm[Ok]):
    pass


class UnionDefaultRequestForm[S: SuccessForm, E: ErrorForm = NotFound | TimeOut](RequestForm[S, E]):
    pass


class AllDefaultsRequestForm[S: SuccessForm = Ok, E: ErrorForm = NotFound | TimeOut](
    RequestForm[S, E]
):
    pass


class ChainedDefaultsRequestForm[E1: ErrorForm = NotFound, E2: ErrorForm = E1](
    RequestForm[Ok, E1 | E2 | TimeOut]
):
    pass


class GenericFormDefaultRequestForm[S: SuccessForm = SearchResults[Issue]](RequestForm[S]):
    pass


class NoReturnDefaultRequestForm[S: SuccessForm, E: ErrorForm = NoReturn](
    RequestForm[S, E | GitHubError]
):
    pass


class OkMiddleRequestForm(OkRequestForm):
    pass


class UnrelatedParameterRequestForm[X, E: ErrorForm = Never](OkRequestForm[E]):
    pass


class SelfLoopRequestForm[S: SuccessForm = S](RequestForm[S]):
    pass


class TwoStepLoopRequestForm[S: SuccessForm = P, P: SuccessForm = S](RequestForm[S | P]):
    pass


class ThreeStepLoopRequestForm[A: SuccessForm = C, B: SuccessForm = A, C: SuccessForm = B](
    RequestForm[A | B | C]
):
    pass


class UnionLoopRequestForm[S: SuccessForm = S | Ok](RequestForm[S]):
    pass


class GenericFormLoopRequestForm[S: SuccessForm = SearchResults[S]](RequestForm[S]):
    pass


class FieldsMixin(BaseModel):
    page: int = 1


class PaginatedFirstRequestForm[S: SuccessForm, E: ErrorForm = Never](
    Paginated[int], GitHubRequestForm[S, E]
):
    pass


class PaginatedLastRequestForm[S: SuccessForm, E: ErrorForm = Never](
    GitHubRequestForm[S, E], Paginated[int]
):
    pass


class FieldsMixinRequestForm[S: SuccessForm, E: ErrorForm = Never](
    FieldsMixin, GitHubRequestForm[S, E]
):
    pass


class SearchRequestForm[T](RequestForm[SearchResults[T], GitHubError]):
    pass


class PagesRequestForm[T](RequestForm[Pages[T]]):
    pass


class PairRequestForm[A, B](RequestForm[Pair[A, B]]):
    pass


class PartialPairRequestForm[B](RequestForm[Pair[Issue, B]]):
    pass


class PartialRepeatRequestForm[B](RequestForm[Pair[Issue, B] | Pair[Issue, User]]):
    pass


class PassThroughRequestForm[S: SuccessForm](RequestForm[S]):
    pass


class OuterSearchRequestForm[T](PassThroughRequestForm[SearchResults[T]]):
    pass


class FormOrResultsRequestForm[S: SuccessForm](RequestForm[S | SearchResults[S]]):
    pass


class RepeatAfterFillRequestForm[T](RequestForm[SearchResults[T] | SearchResults[Issue]]):
    pass


class ApiErrorRequestForm[T](RequestForm[Ok, ApiError[T]]):
    pass


class DefaultedSearchResults[T = Issue](SuccessForm):
    items: list[T]


class DefaultItemRequestForm[T = Issue](RequestForm[SearchResults[T]]):
    pass


class OptRequestForm[T](RequestForm[Opt[T]]):
    pass


LegacyS = TypeVar("LegacyS", bound=SuccessForm)
LegacyE = TypeVar("LegacyE", bound=ErrorForm, default=Never)
LegacyT = TypeVar("LegacyT")


class LegacyRequestForm(RequestForm[LegacyS, LegacyE | GitHubError], Generic[LegacyS, LegacyE]):
    pass


class LegacySubRequestForm(LegacyRequestForm[LegacyS, LegacyE], Generic[LegacyS, LegacyE]):
    pass


class LegacyResults(SuccessForm, Generic[LegacyT]):
    items: list[LegacyT]


class LegacySearchRequestForm(RequestForm[LegacyResults[LegacyT]], Generic[LegacyT]):
    pass


class MissingDefaultRequestForm[S: SuccessForm = TypeCheckingOnlyForm](RequestForm[S]):
    pass
