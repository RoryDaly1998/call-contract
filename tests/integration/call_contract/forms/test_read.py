from typing import Annotated, Literal, Never, NoReturn

import pytest
from pydantic import BaseModel, PydanticSchemaGenerationError

from call_contract.forms import RequestForm
from call_contract.forms.read import get_forms
from tests.helpers import (
    ApiError,
    GenericMixin,
    GitHubError,
    GitHubRequestForm,
    Issue,
    IssuesDisabled,
    IssuesRequestForm,
    NotFound,
    Ok,
    OkRequestForm,
    Opt,
    Pages,
    Pair,
    Pending,
    PlainMixin,
    RateLimited,
    SearchResults,
    TimeOut,
    User,
    build_request,
)
from tests.integration.call_contract.forms.helpers import (
    AllDefaultsRequestForm,
    ApiErrorRequestForm,
    ChainedDefaultsRequestForm,
    DefaultedSearchResults,
    DefaultItemRequestForm,
    FieldsMixinRequestForm,
    FormOrResultsRequestForm,
    GenericFormDefaultRequestForm,
    GenericFormLoopRequestForm,
    LayerFourError,
    LayerFourRequestForm,
    LayerOneError,
    LayerThreeError,
    LayerTwoError,
    MissingDefaultRequestForm,
    NoReturnDefaultRequestForm,
    OkGitHubRequestForm,
    OkMiddleRequestForm,
    OptRequestForm,
    OuterSearchRequestForm,
    PagesRequestForm,
    PaginatedFirstRequestForm,
    PaginatedLastRequestForm,
    PairRequestForm,
    PartialPairRequestForm,
    PartialRepeatRequestForm,
    PendingRequestForm,
    RateLimitedRequestForm,
    RepeatAfterFillRequestForm,
    SearchRequestForm,
    SelfLoopRequestForm,
    SharedBeforeAddedRequestForm,
    SharedFirstRequestForm,
    ThreeStepLoopRequestForm,
    TwoStepLoopRequestForm,
    UnionDefaultRequestForm,
    UnionLoopRequestForm,
    UnrelatedParameterRequestForm,
)

pytestmark = pytest.mark.integration


class TestGetFormsPlainRequests:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(RequestForm[Ok]), ((Ok,), ()), marks=pytest.mark.doc_example
            ),
            (build_request(RequestForm[Ok, NotFound]), ((Ok,), (NotFound,))),
            pytest.param(
                build_request(RequestForm[Ok | Pending, NotFound | TimeOut]),
                ((Ok, Pending), (NotFound, TimeOut)),
                marks=pytest.mark.doc_example,
            ),
            (build_request(RequestForm[Ok, Never]), ((Ok,), ())),
            pytest.param(
                build_request(RequestForm[Ok, NoReturn]), ((Ok,), ()), marks=pytest.mark.doc_example
            ),
            (build_request(RequestForm[Ok, NotFound | Never]), ((Ok,), (NotFound,))),
            (build_request(RequestForm[Ok, NotFound | NoReturn]), ((Ok,), (NotFound,))),
            (build_request(build_request(RequestForm[Ok, NotFound])), ((Ok,), (NotFound,))),
            (RequestForm[Ok, NotFound], ((Ok,), (NotFound,))),
        ],
        ids=[
            "success_only",
            "success_and_error",
            "unions_in_both_slots",
            "never_error_slot",
            "no_return_error_slot",
            "never_in_union",
            "no_return_in_union",
            "subclass_of_subclass",
            "parametrised_request_form_passed_directly",
        ],
    )
    def test_reads_forms(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsStackedBases:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(GitHubRequestForm[Ok, NotFound]),
                ((Ok,), (NotFound, GitHubError)),
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(GitHubRequestForm[Ok]),
                ((Ok,), (GitHubError,)),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(GitHubRequestForm[Ok | Pending, NotFound]),
                ((Ok, Pending), (NotFound, GitHubError)),
            ),
            pytest.param(
                build_request(IssuesRequestForm[Ok, NotFound]),
                ((Ok,), (NotFound, IssuesDisabled, GitHubError)),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(RateLimitedRequestForm[Ok, GitHubError | IssuesDisabled]),
                ((Ok,), (GitHubError, IssuesDisabled, RateLimited, TimeOut, NotFound)),
            ),
            (
                build_request(LayerFourRequestForm[Ok, NotFound]),
                (
                    (Ok,),
                    (NotFound, LayerFourError, LayerThreeError, LayerTwoError, LayerOneError),
                ),
            ),
            (build_request(OkRequestForm[NotFound]), ((Ok,), (NotFound, GitHubError))),
            (build_request(PendingRequestForm[Ok]), ((Ok, Pending), (GitHubError,))),
            (build_request(OkGitHubRequestForm), ((Ok,), (GitHubError,))),
        ],
        ids=[
            "two_layers",
            "two_layers_without_error_forms",
            "two_layers_with_success_union",
            "three_layers",
            "three_layers_with_error_union",
            "five_layers",
            "base_fixing_success_form",
            "base_adding_success_form",
            "non_generic_class_between_layers",
        ],
    )
    def test_reads_forms_through_every_layer(self, request_class, expected):
        assert get_forms(request_class) == expected

    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(GitHubRequestForm[Ok, GitHubError | NotFound]),
                ((Ok,), (GitHubError, NotFound)),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(SharedFirstRequestForm[Ok, NotFound]),
                ((Ok,), (GitHubError, NotFound)),
            ),
            pytest.param(
                build_request(SharedBeforeAddedRequestForm[Ok, NotFound]),
                ((Ok,), (NotFound, GitHubError, IssuesDisabled)),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(IssuesRequestForm[Ok, IssuesDisabled | GitHubError]),
                ((Ok,), (IssuesDisabled, GitHubError)),
            ),
            (
                build_request(GitHubRequestForm[Ok | Ok, NotFound | NotFound]),
                ((Ok,), (NotFound, GitHubError)),
            ),
        ],
        ids=[
            "request_lists_shared_form_first",
            "middle_layer_lists_shared_form_first",
            "middle_layer_lists_shared_form_before_its_own",
            "request_repeats_every_shared_form",
            "repeats_within_request",
        ],
    )
    def test_keeps_first_place_of_repeated_forms(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsDefaults:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(OkRequestForm), ((Ok,), (GitHubError,)), marks=pytest.mark.doc_example
            ),
            (build_request(UnionDefaultRequestForm[Ok]), ((Ok,), (NotFound, TimeOut))),
            (build_request(AllDefaultsRequestForm), ((Ok,), (NotFound, TimeOut))),
            pytest.param(
                build_request(ChainedDefaultsRequestForm),
                ((Ok,), (NotFound, TimeOut)),
                marks=pytest.mark.doc_example,
            ),
            (build_request(ChainedDefaultsRequestForm[TimeOut]), ((Ok,), (TimeOut,))),
            (
                build_request(ChainedDefaultsRequestForm[NotFound, RateLimited]),
                ((Ok,), (NotFound, RateLimited, TimeOut)),
            ),
            (build_request(GenericFormDefaultRequestForm), ((SearchResults[Issue],), ())),
            (build_request(NoReturnDefaultRequestForm[Ok]), ((Ok,), (GitHubError,))),
            (build_request(OkMiddleRequestForm), ((Ok,), (GitHubError,))),
            (build_request(UnrelatedParameterRequestForm[int]), ((Ok,), (GitHubError,))),
        ],
        ids=[
            "never_default",
            "union_default",
            "every_parameter_defaulted",
            "default_naming_earlier_parameter",
            "earlier_parameter_filled",
            "both_parameters_filled",
            "generic_form_default",
            "no_return_default",
            "bare_middle_layer",
            "unrelated_parameter_in_map",
        ],
    )
    def test_fills_defaults(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsMixins:
    @pytest.mark.parametrize(
        "request_class",
        [
            build_request(PlainMixin, GitHubRequestForm[Ok, NotFound]),
            build_request(GitHubRequestForm[Ok, NotFound], PlainMixin),
            build_request(GenericMixin[int], GitHubRequestForm[Ok, NotFound]),
            pytest.param(
                build_request(PaginatedFirstRequestForm[Ok, NotFound]),
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(PaginatedLastRequestForm[Ok, NotFound]), marks=pytest.mark.doc_example
            ),
            build_request(FieldsMixinRequestForm[Ok, NotFound]),
        ],
        ids=[
            "plain_mixin_first",
            "plain_mixin_last",
            "generic_mixin",
            "pydantic_generic_mixin_before_generic_base",
            "pydantic_generic_mixin_after_generic_base",
            "mixin_with_fields",
        ],
    )
    def test_ignores_mixins(self, request_class):
        assert get_forms(request_class) == ((Ok,), (NotFound, GitHubError))


class TestGetFormsGenericForms:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(SearchRequestForm[Issue]),
                ((SearchResults[Issue],), (GitHubError,)),
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(SearchRequestForm[Issue | User]),
                ((SearchResults[Issue | User],), (GitHubError,)),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(SearchRequestForm[Issue | Never]),
                ((SearchResults[Issue],), (GitHubError,)),
            ),
            (build_request(PagesRequestForm[Issue]), ((Pages[Issue],), ())),
            (build_request(PairRequestForm[Issue, User]), ((Pair[Issue, User],), ())),
            (build_request(PartialPairRequestForm[User]), ((Pair[Issue, User],), ())),
            (build_request(OuterSearchRequestForm[Issue]), ((SearchResults[Issue],), ())),
            (build_request(FormOrResultsRequestForm[Ok]), ((Ok, SearchResults[Ok]), ())),
            pytest.param(
                build_request(RepeatAfterFillRequestForm[Issue]),
                ((SearchResults[Issue],), ()),
                marks=pytest.mark.doc_example,
            ),
            (build_request(PartialRepeatRequestForm[User]), ((Pair[Issue, User],), ())),
            (build_request(ApiErrorRequestForm[str]), ((Ok,), (ApiError[str],))),
            pytest.param(
                build_request(RequestForm[DefaultedSearchResults]),
                ((DefaultedSearchResults[Issue],), ()),
                marks=pytest.mark.doc_example,
            ),
            (build_request(DefaultItemRequestForm), ((SearchResults[Issue],), ())),
            pytest.param(
                build_request(OptRequestForm[Never]),
                ((Opt[Never],), ()),
                marks=pytest.mark.doc_example,
            ),
            (build_request(RequestForm[SearchResults[Issue]]), ((SearchResults[Issue],), ())),
        ],
        ids=[
            "one_item_shape",
            "union_of_item_shapes",
            "never_in_item_union",
            "nested",
            "two_parameters",
            "partly_filled",
            "through_three_layers",
            "form_and_generic_form_in_one_slot",
            "repeat_once_filled",
            "repeat_once_partly_filled_form_is_filled",
            "generic_error_form",
            "bare_generic_form_with_default",
            "parameter_default",
            "never_where_form_can_use_it",
            "already_filled",
        ],
    )
    def test_fills_parameters_inside_generic_forms(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsPassThrough:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            (build_request(RequestForm[list[Ok]]), ((list[Ok],), ())),
            (build_request(RequestForm[Annotated[Ok, 1]]), ((Annotated[Ok, 1],), ())),
            (
                build_request(RequestForm[Annotated[Ok, {"x": 1}]]),
                ((Annotated[Ok, {"x": 1}],), ()),
            ),
            (build_request(RequestForm[Literal["a"]]), ((Literal["a"],), ())),
            (build_request(RequestForm[Ok | None]), ((Ok, type(None)), ())),
            (build_request(RequestForm[BaseModel]), ((BaseModel,), ())),
            (build_request(RequestForm["Ok"]), (("Ok",), ())),
            (build_request(RequestForm[Ok, list[NotFound]]), ((Ok,), (list[NotFound],))),
        ],
        ids=[
            "list",
            "annotated",
            "unhashable_annotated",
            "literal",
            "none_in_union",
            "base_model_itself",
            "string",
            "list_in_error_slot",
        ],
    )
    def test_passes_values_that_are_not_forms_through(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsErrors:
    @pytest.mark.parametrize(
        ("request_class", "name"),
        [
            pytest.param(build_request(GitHubRequestForm), "S", marks=pytest.mark.doc_example),
            pytest.param(
                build_request(RequestForm[SearchResults]), "T", marks=pytest.mark.doc_example
            ),
        ],
        ids=["bare_base", "bare_generic_form"],
    )
    def test_raises_for_unfilled_type_parameter(self, request_class, name):
        with pytest.raises(TypeError, match=f"Type parameter {name} is left unfilled"):
            get_forms(request_class)

    @pytest.mark.parametrize(
        "request_class",
        [
            pytest.param(build_request(SelfLoopRequestForm), marks=pytest.mark.doc_example),
            pytest.param(build_request(TwoStepLoopRequestForm), marks=pytest.mark.doc_example),
            build_request(ThreeStepLoopRequestForm),
            build_request(UnionLoopRequestForm),
            build_request(GenericFormLoopRequestForm),
        ],
        ids=["self", "two_steps", "three_steps", "through_union", "through_generic_form"],
    )
    def test_raises_for_default_loop(self, request_class):
        with pytest.raises(TypeError, match="leads back to itself"):
            get_forms(request_class)

    def test_propagates_error_reading_default(self):
        with pytest.raises(NameError, match="TypeCheckingOnlyForm"):
            get_forms(build_request(MissingDefaultRequestForm))

    @pytest.mark.doc_example
    def test_propagates_pydantic_error_where_never_does_not_fit(self):
        with pytest.raises(PydanticSchemaGenerationError):
            get_forms(build_request(SearchRequestForm[Never]))

    @pytest.mark.parametrize(
        ("request_class", "name"),
        [(build_request(RequestForm), "Request"), (RequestForm, "RequestForm")],
        ids=["bare_request_form_subclass", "request_form_itself"],
    )
    def test_raises_without_filled_request_form(self, request_class, name):
        with pytest.raises(TypeError, match=f"^{name} must subclass RequestForm"):
            get_forms(request_class)
