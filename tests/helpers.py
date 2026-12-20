from types import new_class
from typing import Never, TypedDict

from pydantic import BaseModel

from call_contract.forms import ErrorForm, RequestForm, SuccessForm


class Ok(SuccessForm):
    pass


class Pending(SuccessForm):
    pass


class NotFound(ErrorForm):
    pass


class TimeOut(ErrorForm):
    pass


class RateLimited(ErrorForm):
    pass


class GitHubError(ErrorForm):
    pass


class IssuesDisabled(ErrorForm):
    pass


class Issue(TypedDict):
    number: int
    title: str


class User(TypedDict):
    login: str


class SearchResults[T](SuccessForm):
    total_count: int
    items: list[T]


class Pair[A, B](SuccessForm):
    first: A | None = None
    second: B


class Opt[T](SuccessForm):
    value: T | None = None


class Pages[T](SuccessForm):
    pages: list[SearchResults[T]]


class ApiError[T](ErrorForm):
    detail: T


class PlainMixin:
    pass


class GenericMixin[T]:
    pass


class Paginated[T](BaseModel):
    cursor: T | None = None


class GitHubRequestForm[S: SuccessForm, E: ErrorForm = Never](RequestForm[S, E | GitHubError]):
    pass


class IssuesRequestForm[S: SuccessForm, E: ErrorForm = Never](
    GitHubRequestForm[S, E | IssuesDisabled]
):
    pass


class OkRequestForm[E: ErrorForm = Never](RequestForm[Ok, E | GitHubError]):
    pass


def build_request(*bases):
    return new_class("Request", bases)
