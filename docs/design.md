# call-contract design

**Status:** design agreed, v0 being built. **Last updated:** 2026-12-31.

Decisions, with the alternatives considered, are recorded in [decisions_log.md](decisions_log.md).

**"We recommend" marks advice, not a rule.** The library accepts the alternatives, and does not check whether you follow the advice. Everything else describes what the library does, or a limit set by Python, pydantic, httpx2 or a type checker. §10.1 lists every rule that `Contract` enforces.

**The examples use GitHub's REST API where they can,** because most developers have used it. Where it cannot show a point, such as an error sent inside a 200 response, an example uses another API or a generic one instead.

## 1. Purpose

call-contract describes an external API call as one class, its **contract**: the request it sends, the success responses it expects, and every error form the API can return, including errors that arrive inside a 200 response.

A request is checked against the contract when you build it. A client then sends it through an httpx2 client you provide, checks the response against the contract, and gives back either the typed success or the typed error form that matched. You choose whether error forms are raised or returned.

A contract is meant to describe every response you expect. A response that matches none of its forms is a gap in the contract, so it raises by default (§10.3.2).

Typed results are the point of a contract, so a contract never lets type checkers quietly treat a form as `Any`. Any arrangement of forms that would do so raises `ContractError` when the contract's class is defined, as its module is imported (§10.1), such as a request base used without the success form it needs, or a generic form used without its item type ([decision 59](decisions_log.md)).

It adds no speed and no new kind of validation: pydantic does the validating. Its job is to make an API's contract readable in one place, so that the code calling it never has to dig through a raw response to find out whether the call worked.

### 1.1 The problem it solves

Many APIs report failure in the body of a successful response:

- GitHub's OAuth token endpoint answers `200 {"error": "slow_down", "interval": 10, ...}` when a login is polled too often (checked 2026-12-18).
- GraphQL APIs answer `200 {"data": null, "errors": [...]}`.

HTTP clients see a 200 and treat it as success, so each caller re-checks the body by hand. Describing both forms takes several pydantic models, a union, and code that picks between them, spread over several places. call-contract puts all of it in one class and does the picking. It makes defining HTTP contracts easier and more readable.

## 2. Scope

**In v0:**

- Outgoing calls: your code calls someone else's API.
- Synchronous calls through an `httpx2.Client`.
- JSON and form-encoded request bodies, with path, query and header fields.
- Matching a response by status code, headers and body content.

**Not in v0:**

- **Receiving requests.** A contract describes a call from both sides, so a receiver can be added later without changing contracts ([decision 1](decisions_log.md)), but v0 only sends.
- **Async.** Only the send step (§9.3, step 3) would differ: an `httpx2.AsyncClient` version awaits `send`, and every other step stays the same. A method that awaits must itself be async, so async support needs its own `AsyncClient` class with its own `call` and `try_call`, each tested and type-checked separately. Contracts do not depend on how a call is sent, so async can be added later without changing them.
- **Multipart request bodies.** File uploads need `multipart/form-data`, which would be a third `encoding` value alongside `"json"` and `"form"`.
- **Describing success responses that are not JSON.** A success form with no body fields accepts a 2xx response whatever its body, so a call whose success response is XML, plain text or a file download can still be made (§7.1), and its body read from the form's `raw_response` (§6.4). What v0 cannot do is describe what such a body must look like for the response to count as a success.
- **Streaming responses.** Newline-delimited JSON and server-sent events arrive as many messages, which does not fit a contract describing one request and one response.
- **Transports other than HTTP.** The matching core is kept free of HTTP types so that one could be added later, JSON-RPC over stdio or WebSockets being the likeliest (§12.1).
- **Generating contracts.** Writing contract source files from a JSON Schema or OpenAPI document, or from sample responses, is planned for later (§13).
- **Shorter markers.** `PathField[int]` could stand for `Annotated[int, Path()]`, with `QueryField`, `HeaderField`, `StatusField` and `BodyField` working the same way. They are optional extras that only save typing, so they can be added later without changing existing contracts. A field with a custom name, such as `Header("x-api-key")`, would still need `Annotated`. A prototype worked in pydantic and passed all three type checkers (2026-12-15: pydantic 2.14.4, pyright 1.1.414, mypy 2.4.1, ty 1.4.0).
- **Paging, retries and logging.** They differ for every API and every place the code runs, so they stay in your code. §5.5 shows how we recommend calling a paged API. httpx2 already provides default headers and `event_hooks` for logging.
- **Credentials.** See §8.

## 3. Terms

| Term | Meaning |
|---|---|
| **API request base** | A subclass of `RequestForm` that an API defines once, with the errors its calls share built in (§4.2) |
| **Base contract** | A contract marked `base=True` that only holds settings shared by other contracts, and is not a call itself (§4) |
| **Client** | call-contract's `Client`, which runs a contract: it sends the request through the httpx2 client, matches the response, and returns or raises the result (§9.1) |
| **Contract** | A class describing one call: its method, URL and encoding, with the request form, success forms and error forms inside it |
| **Default error form** | An error form for a common status code, supplied by the library and tried after the contract's own error forms |
| **Error form** | An `ErrorForm` subclass: a pydantic model of a response that means the call failed. A contract may have multiple |
| **Form** | A request, success or error form. Where this document talks about matching a response, "form" means the success and error forms |
| **Generic form** | A success or error form with type parameters of its own, filled in where it is used: `SearchResults[T]` used as `SearchResults[Issue]` (§4.2) |
| **httpx2 client** | The `httpx2.Client` you create and give to the client. It does the sending, and knows nothing about contracts (§9.1) |
| **Marker** | A library object inside `Annotated` that says where a field's value comes from or goes: `Status()`, `Header()`, `Path()`, `Query()` or `Body()`. A marked field is named after its marker, such as a status field or a header field. `AnyItem()` adds a matching rule instead |
| **Request form** | A `RequestForm` subclass: the pydantic model of what is sent, its body, path, query and header fields. It names the call's success forms and error forms. A contract must have exactly one, either directly or inherited |
| **Shape** | The type of a JSON object or array nested inside a body, usually a `TypedDict` (§6.8) |
| **Success form** | A `SuccessForm` subclass: the pydantic model of a response that means the call worked. A contract may have multiple |
| **Unexpected response** | A response that matches no success form and no error form. It raises `UnexpectedResponse` by default |

## 4. Contracts

A contract is a subclass of `Contract`. Everything about the call sits inside it:

```python
from typing import Annotated, Literal
from call_contract import Contract, ErrorForm, Path, RequestForm, SuccessForm


class GetRepo(Contract):
    method = "GET"
    url = "https://api.github.com/repos/{owner}/{repo}"

    class Ok(SuccessForm):
        full_name: str
        private: bool

    class RepoNotFound(ErrorForm):
        message: Literal["Not Found"]

    class Request(RequestForm[Ok, RepoNotFound | GitHubError]):
        owner: Annotated[str, Path()]  # fills {owner} in the url
        repo: Annotated[str, Path()]  # fills {repo}
```

```python
repo = client.call(GetRepo.Request(owner="octocat", repo="Hello-World"))  # typed as GetRepo.Ok
```

- **`Request` describes what you send and names the possible results.** Its fields are the request body, unless marked to go in the URL or headers (§5). Its base, `RequestForm[success forms, error forms]`, comes from the library and lists the forms the response can match. The error forms can be left out, `RequestForm[Ok]`, for a call that relies on the default error forms alone ([decision 4](decisions_log.md)). The type checker reads that list to know what a call returns (§11). When a response comes back, the client checks it against each form in that list in turn, in the order of §7, until one fits. That is how it decides whether the response is a success or one of the errors. The forms must be defined before `Request`, either above it in the contract or outside the contract. Each is written as the class itself, not as its name in quotes: `RequestForm["Ok"]` raises `ContractError` (§10.1). Type checkers read the name as the class, but when the contract runs it is only a string, and the form can always be defined above instead ([decision 62](decisions_log.md)).
- **A call can have more than one success form** ([decision 48](decisions_log.md)). Some APIs answer a 200 with the result, or a 202 with a job ID to check later. List both, `RequestForm[Finished | Pending, Failed]`, and they are tried in the order listed. `call` is then typed as returning `Finished | Pending`, so your code checks which one it got.
- **You pass only the request to a call,** as in `client.call(GetRepo.Request(...))`. When a contract is defined, `Contract` records on its `Request` class which contract it belongs to, so the client can look up the method, URL and other settings from there.
- **A contract can inherit its request from another contract** ([decision 51](decisions_log.md)). If `GetUserV2(GetUser)` changes only the `url`, the library gives it its own copy of `Request`, a subclass of `GetUser.Request`, so each request leads to the right contract. The copy keeps the same fields and the same list of forms.
- **A request class belongs to one contract** ([decision 57](decisions_log.md)). If two contracts both set `Request = SharedRequest`, the second raises `ContractError`, because the class could lead to only one of them and the other's calls would go to the wrong URL. Give each contract its own subclass instead:

  ```python
  class Request(SharedRequest):
      pass
  ```

- **A contract cannot replace a form or `Request` it inherits** ([decision 52](decisions_log.md)). If `GetUser` defines `Ok`, then `GetUserV2(GetUser)` defining its own `Ok` raises `ContractError`. A child can change settings such as `url`, but not the parent's classes. When the request or the forms differ, write two separate contracts, and put any settings they share on a base contract (below). A base contract normally holds only settings, so the contracts below it define their own `Ok` and `Request` as usual.
- **Each form says what it is.** The success form subclasses `SuccessForm` and each error form subclasses `ErrorForm`, so a reader can tell them apart at a glance ([decision 12](decisions_log.md)). Both are pydantic models, and each adds the raw response as `raw_response` (§6.4). A form is one kind or the other: one that subclasses both raises `ContractError` (§10.1). `try_call` returns success and error forms alike (§9), so the form's type is the only sign of whether the call worked, and a form of both kinds would hide it. If a success and an error have the same fields, put the fields on a plain pydantic model and make two forms from it: `class Saved(Message, SuccessForm)` and `class Failed(Message, ErrorForm)`.
- **A form's fields decide whether it matches.** `message: Literal["Not Found"]` both describes the field and rejects any other value, so `RepoNotFound` matches only that error. Fields can also read the status code and headers, so everything that identifies a response is written the same way, as fields (§6.1).
- **The contract holds no logic.** It only describes the call. `Contract` checks it when the class is defined, so a broken contract fails at import, not on its first call. §10.1 lists every check.
- **We recommend defining shared error forms once, outside any contract.** An API's common errors, such as the `message` and `documentation_url` that GitHub sends with every error, can then be listed in the `RequestForm[...]` of every contract that can return them: `RequestForm[Ok, RepoNotFound | GitHubError]`. The library does not enforce an order, but we recommend listing shared forms last. Forms are tried in the order listed, and a shared form is usually wider, so if `GitHubError` came first it would also match a "Not Found" response, and `RepoNotFound` would never be reached. A shared form is not inherited from a base contract: a contract whose request does not include it does not recognise that error, and such a response raises `UnexpectedResponse`. To include it without repeating it in every contract, an API can define its own request base (§4.2).
- **You can give a list of forms a name, with a type alias** ([decision 65](decisions_log.md)). With `type SharedErrors = RateLimited | GitHubError`, `RequestForm[Ok, SharedErrors]` is the same as `RequestForm[Ok, RateLimited | GitHubError]`. The older `SharedErrors = RateLimited | GitHubError`, without `type`, works too.
  - **It works wherever forms are listed:** on its own, in a union, inside another alias, passed to a request base, or as a type parameter's default (§4.2). pyright, mypy and ty follow it in each of these (checked on pyright 1.1.414, mypy 2.5.0 and ty 1.4.0).
  - **It keeps its place in the order.** The alias's forms are tried where the alias is listed, in the order the alias gives them. There is one exception, for an alias given a union in its brackets. If one request lists `WithShared[NotFound | Gone]` (`WithShared` is below) and a later one lists `WithShared[Gone | NotFound]`, the later request tries `NotFound` first too. pydantic treats the two as equal and reuses the class it built for the first (checked 2026-12-30 on pydantic 2.14.4), so the library never sees the second order. If the order matters, give the second list its own name, `type GoneFirst = WithShared[Gone | NotFound]`, and list `GoneFirst`, or write the union out in full.
  - **An alias can have type parameters of its own.** With `type WithShared[E: ErrorForm] = E | RateLimited | GitHubError`, `RequestForm[Ok, WithShared[NotFound]]` is the same as `RequestForm[Ok, NotFound | RateLimited | GitHubError]`. This is a lighter way to share errors than a request base (§4.2), for when the base would add nothing else. The parameters follow the same rules as a base's: one left out takes its default, one with no default must be filled in, and one filled with `Never` adds nothing. The one difference is a parameter the alias never uses, as in `type Always[E] = NotFound`. It can be left out, because the alias stands for the same forms whatever fills it. pyright, mypy and ty follow these aliases too (checked on the same versions). Only ordinary type parameters, such as `E`, are supported: `*Ts` and `**P` are not, because neither stands for a form.
  - **We recommend declaring every type parameter an alias uses,** as `WithShared` does. An alias written inside a generic class can use that class's type parameters without declaring them. In the list of forms, each one takes the value the class was given, or its default, but only if the alias is listed in that class's own `RequestForm[...]` or other request base. Used anywhere else, such as `Base.Errors` in `class Base[E: ErrorForm = NotFound, F = Base.Errors](RequestForm[Ok, F])`, the alias does not see that value. `Base[Gone]` then lists `NotFound`, the default of `E`, with no error, and if `E` had no default it would raise `ContractError`. Declaring the parameter avoids this: `F = WithShared[E]` lists `Gone`. Also, pyright, mypy and ty all report errors for code written this way (checked 2026-12-30 on pyright 1.1.414, mypy 2.5.0 and ty 1.4.0). Inside a form's brackets, as in `Page[Errors]`, it raises `ContractError` (§10.1). pydantic sees only the alias's name there, so it would leave the parameter unfilled, and the form could then accept anything.
  - **An alias can name itself inside a form's brackets, but not in the list of forms.** `type CommentTree = Replies[CommentTree]`, with a generic form `Replies[T]`, describes replies that hold more replies, to any depth. pydantic can build it, and pyright, mypy and ty accept it (checked 2026-12-28 on pydantic 2.14.4, pyright 1.1.414, mypy 2.5.0 and ty 1.4.0). Always write it by its name, `CommentTree`. If `Replies[CommentTree]` is written out before the alias is first used, pydantic leaves the alias pointing at a placeholder instead of the form (checked 2026-12-28 on pydantic 2.14.4), and `Contract` rejects it as not a form (§10.1). An alias that has type parameters cannot name itself even there, as in `type Thread[T] = Page[T, Thread[T]]`. pydantic never finishes building it (checked 2026-12-30 on pydantic 2.14.4), so it raises `ContractError` (§10.1). An alias that names itself can also be used inside only one other form in the whole program. With `Page[CommentTree]` in one request, writing `Pair[CommentTree, int]` in the same request or any other raises pydantic's `PydanticUserError` (checked 2026-12-30 on pydantic 2.14.4). A base that lists `Pair[CommentTree, T]` fails the same way even if it is the only one, because filling in `T` makes a second form. To use it in several forms, write a class instead, `class CommentTree(Replies["CommentTree"])`. `type Errors = Errors | NotFound` names itself in the list, so it never ends in forms and raises `ContractError` (§10.1).

```python
class GitHubError(ErrorForm):
    message: str
    documentation_url: str
```

- **We recommend not narrowing a shared form by inheritance.** `RepoNotFound` repeats `message` instead of subclassing `GitHubError` and narrowing `message: str` to a literal. The library accepts either, but pyright and ty reject narrowing an inherited field's type, because pydantic fields can be reassigned. A base class can still share fields that subclasses leave unchanged.
- **Contracts can share settings through a base contract.** We recommend putting settings common to an API's contracts, such as the encoding, on an intermediate class marked `base=True` ([decision 47](decisions_log.md)). The mark says that the class only holds shared settings and is not a call itself, so it needs no `method`, `url` or `Request` (§4.1). Settings are ordinary class attributes, so a contract that sets one itself, such as `encoding = "json"`, overrides it for that contract only. A setting cannot be changed for a single call: a call that needs a different setting needs its own contract.

```python
class GitHubOAuthContract(Contract, base=True):
    encoding = "form"


class RequestDeviceCode(
    GitHubOAuthContract
):  # sends a form body, inherited from GitHubOAuthContract
    method = "POST"
    url = "https://github.com/login/device/code"
    ...  # the forms and Request


class PollToken(GitHubOAuthContract):  # sends a form body too
    method = "POST"
    url = "https://github.com/login/oauth/access_token"
    ...
```

These two calls are GitHub's OAuth device flow, which logs a user in from a command-line tool. Its endpoints are on `github.com`, not `api.github.com`, and they answer in JSON only when asked, so their httpx2 client sends `Accept: application/json` (§9.1).

### 4.1 Contract settings

`Contract` checks the required settings when the class is defined (§10.1). A setting inherited from another contract counts as set. A class marked `base=True` skips this check. `base` defaults to `False` and is not inherited, so the contracts below a base contract are checked as usual.

| Attribute | Required | If left out |
|---|---|---|
| `method` | Yes | The class fails to define |
| `url` | Yes | The class fails to define |
| `Request` | Yes | The class fails to define |
| `encoding` | No | `"json"` |
| `default_errors` | No | `True`: the default error forms apply |

**`url` can be relative** ([decision 36](decisions_log.md)). A relative `url` is joined to the `base_url` of your httpx2 client, so the same contracts can call GitHub.com or a self-hosted GitHub Enterprise Server. An absolute `url` is used as it is (checked on httpx2 2.18.1):

```python
class GetRepo(Contract):
    method = "GET"
    url = "/repos/{owner}/{repo}"
    ...


github = httpx2.Client(base_url="https://api.github.com")
# sends to https://api.github.com/repos/octocat/Hello-World

enterprise = httpx2.Client(base_url="https://github.example.com/api/v3")
# sends to https://github.example.com/api/v3/repos/octocat/Hello-World
```

### 4.2 API request bases

`RequestForm` is the standard base for every request form, and it is all most contracts need. Optionally, an API whose calls can all return the same errors can define its own request base once, with those errors built in ([decision 24](decisions_log.md)):

```python
from typing import Never


class GitHubRequestForm[S: SuccessForm, E: ErrorForm = Never](RequestForm[S, E | GitHubError]):
    pass


class GetRepo(Contract):
    method = "GET"
    url = "https://api.github.com/repos/{owner}/{repo}"

    class Ok(SuccessForm):
        full_name: str
        private: bool

    class RepoNotFound(ErrorForm):
        message: Literal["Not Found"]

    class Request(
        GitHubRequestForm[Ok, RepoNotFound]
    ):  # the same as RequestForm[Ok, RepoNotFound | GitHubError]
        owner: Annotated[str, Path()]
        repo: Annotated[str, Path()]
```

- **It is plain Python generics.** `GitHubRequestForm[Ok, RepoNotFound]` stands for `RequestForm[Ok, RepoNotFound | GitHubError]`, and type checkers substitute it the same way, so `try_call`'s return type still names `GitHubError`. pydantic does not carry the substitution through the subclass: it records `GitHubRequestForm[Ok, RepoNotFound]` and `RequestForm[S, E | GitHubError]` separately (checked on pydantic 2.14.4). So the library substitutes the parameters itself when it reads a request's forms, as the contract is defined (§10.1), and drops `Never` from the result, so that `GitHubRequestForm[Ok]` comes out as `GitHubError` alone.
- **`= Never` makes the error forms optional.** `Never` is Python's type for "no possible value", so `Never | GitHubError` is just `GitHubError`. A call with no errors of its own can then be written `GitHubRequestForm[Ok]`. Without the default, it would have to be `GitHubRequestForm[Ok, Never]`. `NoReturn`, the older name for the same type, counts as `Never` wherever forms are listed, as it does for type checkers. At runtime the two are different objects (checked on Python 3.15.2), so the library treats them alike itself ([decision 63](decisions_log.md)).
- **A parameter left out takes its default, and one with no default must be filled in.** A base written without brackets fills each parameter with its default, as type checkers do. A base that fixes the success form, `class OkBase[E: ErrorForm = Never](RequestForm[Ok, E | GitHubError])`, can be used as `class Request(OkBase)`, whose only error form is `GitHubError`. A parameter with no default left unfilled, as in `class Request(GitHubRequestForm)`, raises `ContractError` when the contract is defined (§10.1). With their default settings, type checkers report nothing there and type the missing forms as `Any`, so the request would silently lose its types ([decision 59](decisions_log.md)). A default can name an earlier parameter, as in `[E1: ErrorForm, E2: ErrorForm = E1]`, and is filled in the same way.
- **A default that leads back to itself raises `ContractError`** ([decision 61](decisions_log.md)). `[S: SuccessForm = S]`, or two defaults that name each other, can never be filled. Python accepts them, because it reads a default only when something asks for it, and ty does not report `[S = S]` (checked on ty 1.4.0), so the library checks for them when it fills defaults (§10.1). A few raise Python's `RecursionError` instead, such as `class Base[T = Page[list[T]]](RequestForm[Page[list[T]]])`. pydantic recurses while `Base` is being defined (checked 2026-12-30 on pydantic 2.14.4), before the library reads any forms.
- **The shared errors come last.** `E | GitHubError` puts them after the contract's own forms, which is the order we recommend (§7), since a shared form is usually the more general one.
- **A base can be built on another base.** Each layer adds its own shared forms, and the library fills in the parameters of every layer in turn. Here, a base for calls on a repository's issues adds `IssuesDisabled`, for the 410 Gone that GitHub returns when a repository has issues turned off. The request is `CreateIssue`'s, whose forms `Created` and `ValidationFailed` are shown below. pyright, mypy and ty follow every layer too (checked on pyright 1.1.414, mypy 2.5.0 and ty 1.4.0):

  ```python
  class IssuesRequestForm[S: SuccessForm, E: ErrorForm = Never](
      GitHubRequestForm[S, E | IssuesDisabled]
  ):
      pass


  class Request(
      IssuesRequestForm[Created, ValidationFailed]
  ):  # the same as RequestForm[Created, ValidationFailed | IssuesDisabled | GitHubError]
      ...
  ```

- **A form listed twice is tried once, in its first position.** Repeats are dropped after the parameters of every layer are filled in, so two forms that become the same once filled, such as `SearchResults[T] | SearchResults[Issue]` with `T` filled as `Issue` (below), count as a repeat. A form written once with a `type` alias in its brackets and once with the types the alias stands for does not. With `type Item = Issue | PullRequest`, `SearchResults[Item] | SearchResults[Issue | PullRequest]` is two forms, because pydantic builds a class for each (checked 2026-12-29 on pydantic 2.14.4) and the library leaves the alias as you wrote it ([decision 65](decisions_log.md)). Both accept the same data, so the only effect is that a response can be checked against the same shape twice. If a contract lists a form that its base also adds, `GitHubRequestForm[Ok, GitHubError]` gives `GitHubError` once, so a contract can move a shared form earlier by listing it itself. A layer between them can do the same: with each layer writing `E` first, the layer nearest the request decides the order. A base built on `GitHubRequestForm[S, E | GitHubError | IssuesDisabled]` tries `GitHubError` before `IssuesDisabled`.
- **A base can pass its parameter into a generic form, and the library fills it in** ([decision 60](decisions_log.md)). A generic form has type parameters of its own, so one class can describe many responses that differ only in one type. GitHub's issue search, `GET /search/issues`, answers with `total_count`, `incomplete_results` and a list of `items` (checked 2026-12-20), so a base can describe that response once and leave the item shape to each request:

  ```python
  class Issue(TypedDict):
      number: int
      title: str


  class SearchResults[T](SuccessForm):
      total_count: int
      items: list[T]


  class SearchRequestForm[T](RequestForm[SearchResults[T], GitHubError]):
      pass


  class Request(
      SearchRequestForm[Issue]
  ):  # the same as RequestForm[SearchResults[Issue], GitHubError]
      q: Annotated[str, Query()]
  ```

  pyright, mypy and ty read the success form as `SearchResults[Issue]` (checked on pyright 1.1.414, mypy 2.5.0 and ty 1.4.0). pydantic records `SearchResults[T]` with `T` unfilled, and would then accept any items (checked on pydantic 2.14.4), so the library fills `T` in itself, at any depth, as `items: list[Issue]` here. A union is kept as a union: `SearchRequestForm[Issue | PullRequest]` gives `SearchResults[Issue | PullRequest]`, and so does an alias for the same union (§4).
- **A generic form written without brackets takes its defaults, like a base.** `RequestForm[SearchResults]` raises `ContractError` (§10.1), because `T` has no default, and type checkers report nothing and read it as `SearchResults[Any]` (checked on pyright 1.1.414, mypy 2.5.0 and ty 1.4.0). A form declared `class SearchResults[T = Issue]` and used without brackets is `SearchResults[Issue]` ([decision 59](decisions_log.md)). A generic `TypedDict` or dataclass inside a form's brackets is different if a default names an earlier parameter. With `class Edge[A, B = A](TypedDict)`, write `Page[Edge[int, int]]`, not `Page[Edge[int]]`. pyright, mypy and ty read the two as the same, but Python leaves `B` as `A` (checked 2026-12-30 on Python 3.15.2, pyright 1.1.414, mypy 2.5.0 and ty 1.4.0), so the library sees an unfilled parameter and raises `ContractError`.
- **A parameter filled with no forms becomes `Never` inside a generic form.** In a slot of `RequestForm[...]`, `Never` drops out (above), but a generic form needs a type for each parameter, so `SearchResults[Never]` is built and pydantic decides whether it works. A form whose field is `T | None` can use it, and accepts only `None` there. A form whose field is `list[T]` cannot, and pydantic refuses to build it (checked on pydantic 2.14.4), so the contract raises `ContractError` (§10.1, [decision 60](decisions_log.md)).
- **Check a result against the form without its brackets.** Write `isinstance(result, SearchResults)` or `case SearchResults():`, not `isinstance(result, SearchResults[Issue])`. pydantic [strongly advises against](https://github.com/pydantic/pydantic/blob/main/docs/concepts/models.md) checking against a filled form (checked 2026-12-27), and two ways of writing the same filled form can give different classes. To tell apart two forms that differ only in what fills them, give each a name and list those instead: `class IssueResults(SearchResults[Issue])` and `class UserResults(SearchResults[User])`.
- **A form filled with only `None` is the class you would write yourself, unless the `None` is nested** ([decision 64](decisions_log.md)). Python stores the `None` in a union such as `T | None` as its type, `NoneType`, and pydantic keeps `Page[None]` and `Page[NoneType]` as separate classes (checked on Python 3.15.2 and pydantic 2.14.4). We have reported this to pydantic (§14). For a generic form `Page[T]`, this is the intended behaviour:

  | The base lists | `T` filled with | The form is |
  |---|---|---|
  | `Page[T \| None]` | `None`, or no forms | `Page[None]`, because the library changes `NoneType` back |
  | `Page[list[T \| None]]` | `None`, or no forms | `Page[list[NoneType]]`, because the library does not look inside other types |
  | `Page[list[T \| None]]` | `Issue` | `Page[list[Issue \| None]]` |

  `Page[list[NoneType]]` accepts the same values as `Page[list[None]]`, but it is a different class, so listing both does not count as a repeat. To avoid this, we recommend listing `Page[list[T]]` in the base, and filling `T` with `Issue | None` in the requests that need it.
- **A class has one request base.** `Request`, and every base it is built on, inherits from at most one subclass of `RequestForm`. Other bases are allowed, before or after the request base, such as a plain mixin or a generic pydantic model like `Paginated[int]`. `class Request(GitHubRequestForm[Ok], SlackRequestForm[Ok])` raises `ContractError` when the contract is defined (§10.1), because a request calls one API and there is no sensible order for two sets of shared forms ([decision 58](decisions_log.md)). This is checked before the forms are read, since reading them through two request bases would keep one base's forms and lose the other's, or report a parameter left unfilled instead of the real problem.
- **It is optional and can be mixed.** Contracts of the same API can use `RequestForm` directly, for example a call that cannot return the shared error.
- **The cost is visibility.** The shared errors no longer appear in each contract, only in the base's definition, so we recommend a name for the base that says what it adds.

**One call can handle a shared error its own way.** List a more specific form, and it is tried before the shared one. It can subclass the shared form to add a field, such as the `errors` list that GitHub adds to a 422 Validation Failed:

```python
class CreateIssue(Contract):
    method = "POST"
    url = "https://api.github.com/repos/{owner}/{repo}/issues"

    class Created(SuccessForm):
        number: int

    class ValidationFailed(GitHubError):  # GitHubError's fields, plus one more
        errors: list[dict[str, str]]

    class Request(
        GitHubRequestForm[Created, ValidationFailed]
    ):  # tries ValidationFailed, then GitHubError
        owner: Annotated[str, Path()]
        repo: Annotated[str, Path()]
        title: str
```

An error without `errors` does not fit `ValidationFailed`, so it matches `GitHubError`. To leave the shared error out of a call completely, use `RequestForm[Created, ValidationFailed]` instead. The same response then raises `UnexpectedResponse`, unless a default error form matches its status code (§6.2).

A `ValidationFailed` is also a `GitHubError`, because it subclasses it. In a `match`, put `case CreateIssue.ValidationFailed():` before `case GitHubError():`, or the shared case takes both.

### 4.3 Required and optional fields

Every field of a form, request, success or error, is either required or optional. pydantic's rules apply unchanged:

- A field with no default is **required**: `title: str`.
- A field with a default is **optional**: `per_page: int = 30`, `cursor: str | None = None`.
- `cursor: str | None` with no default is required but may be `null`. It must be present, even if only as `null`.

The same rule has a different effect on each side of the call:

| Model | A required field is missing | Result |
|---|---|---|
| Request form | When the request is built | pydantic's `ValidationError`; nothing is sent |
| Success form | When the response is matched | Not a success; the error forms are tried next |
| Error form | When the response is matched | That form does not match; the next one is tried |

A response that no form accepts raises `UnexpectedResponse` (§7).

### 4.4 Aliases

A field whose JSON key is not a usable Python name, such as `fileId` or `@type`, takes the key as an alias, with pydantic's `Field(alias=...)` inside `Annotated` ([decision 35](decisions_log.md)). It is written the same way on request and response forms. Your code uses the field's name, and the API sees the alias:

```python
class Request(RequestForm[Ok]):
    file_id: Annotated[str, Field(alias="fileId")]


Request(file_id="F1")  # sends {"fileId": "F1"}
```

- **We recommend writing the alias inside `Annotated`, not after an `=`.** With `file_id: str = Field(alias="fileId")`, the request works when it runs, but pyright and mypy reject `Request(file_id=...)`, because they read the alias and expect `fileId`. They do not read an alias inside `Annotated`, so they expect the field's name (checked on pyright 1.1.414, mypy 2.4.1 and ty 1.4.0).
- **Request forms are built with the field's name and sent with the alias.** `RequestForm` sets pydantic's `validate_by_name=True`, and the client serialises the request with `by_alias=True`. Without them, pydantic would accept only `fileId` when the request is built, and send `file_id` (checked on pydantic 2.14.4). Neither is a switch the library offers.
- **The alias is sent at every depth,** so an alias inside a nested shape (§6.8) works too. A nested `TypedDict` can be built with either name. A nested `BaseModel` follows its own settings, so to build it with the field's name, set `validate_by_name=True` on that model (checked on pydantic 2.14.4).
- **Response forms read the key the alias names,** as pydantic does by default. A response form built by hand, as in a test, must also be given the alias. Type checkers expect the field's name there, so we recommend testing through `MockTransport` instead (§9.4).
- **pydantic's alias generators work the same way.** Instead of an alias on every field, a form can set `alias_generator=to_camel` in its config, and pydantic gives every field a camelCase alias (checked on pydantic 2.14.4).
- **Path, query and header fields take their name from their marker first.** A name given to the marker, `Query("page[size]")`, comes first, then the field's alias, then the field's own name (§5.1, §5.2). An alias made by an alias generator counts as the field's alias. So on a form with `alias_generator=to_camel`, a header field `retry_after` with a plain `Header()` reads the header `retryAfter`, not `retry-after`. On such a form, name each header in its marker: `Header("retry-after")`.

### 4.5 Models from elsewhere

The fields can come from any pydantic model, and call-contract does not care where it comes from ([decision 3](decisions_log.md)). A model generated from JSON Schema or OpenAPI, such as GitHub's published OpenAPI description, becomes a success, error or request form by inheriting from both the generated model and the library's base class:

```python
class CreateRepo(Contract):
    method = "POST"
    url = "https://api.github.com/user/repos"

    class Created(FullRepository, SuccessForm):
        pass

    class Request(NewRepository, RequestForm[Created, GitHubError]):
        pass
```

Each parent supplies something different. The external model supplies the fields, and so decides what matches. The library's base says which kind of form the class is, so `Contract` and the client can recognise it. `SuccessForm` and `ErrorForm` also add `raw_response`.

The body need not be `pass`. It can add fields the external model lacks, such as a header field that a generator would not know about:

```python
class Created(FullRepository, SuccessForm):
    request_id: Annotated[str, Header("x-github-request-id")]
```

An external model must be subclassed like this. Aliasing it inside the contract (`Created = FullRepository`) does not work: the alias is not a `SuccessForm`, so `Contract` rejects it (§10.1), and mypy does not accept a class attribute as a type.

- **The external model must be a pydantic v2 `BaseModel`.** A dataclass, a `TypedDict` or a pydantic v1 model cannot be inherited from like this. A `TypedDict` can still be the type of a field (§6.8).
- **Its settings come with it.** If a generator set `extra="forbid"`, a response form rejects fields it does not name. On a request form, the settings `RequestForm` makes itself win: `extra`, `frozen`, `hide_input_in_errors` and `validate_by_name`. To change one, set it on the form's own class statement (checked on pydantic 2.14.4).
- **Generated models are often too loose to match on.** Generators tend to write `ok: bool` rather than `ok: Literal[True]`, and a loose success form can swallow errors (§7.2). We recommend checking the fields that decide matching, and tightening them in the generator's settings or in the model itself. Tightening them in the subclass works when it runs, but type checkers reject narrowing an inherited field's type (§4).

## 5. Requests

A request form's fields are the body, unless a marker sends them somewhere else: `Path()` and `Query()` into the URL, and `Header()` into the headers.

**Unmarked fields are the body on every method, `GET` included** ([decision 42](decisions_log.md)). HTTP gives a `GET` body no defined meaning, and some servers drop it, but some APIs rely on one, such as Elasticsearch's search. So `Contract` does not reject body fields on any method. A field meant for the query string needs `Query()`, and leaving it out is a bug in the contract.

**A request accepts only the fields its form defines** ([decision 54](decisions_log.md)). Any other field raises pydantic's `ValidationError` when the request is built, so a misspelled optional field is not silently ignored:

```python
ListIssues.Request(
    owner="octocat", repo="Hello-World", per_pge=5
)  # ValidationError: per_pge, Extra inputs are not permitted
```

`RequestForm` does this by setting pydantic's `extra="forbid"` as its default. A form can change it on the class statement: `class Request(RequestForm[Ok], extra="allow")` accepts unknown fields and sends them in the body, and `extra="ignore"` drops them. A nested `TypedDict` follows the form's setting, but a nested `BaseModel` uses its own (§6.8.3). Response forms drop unknown fields by default instead (§6.6), because an API can add a field to its responses at any time.

### 5.1 Path and query parameters

A request field marked `Path()` fills a `{placeholder}` in the contract's `url`, and a field marked `Query()` is added to the query string. Unmarked fields are the body (above), and the markers work like `Header()` ([decision 28](decisions_log.md)):

```python
class ListIssues(Contract):
    method = "GET"
    url = "https://api.github.com/repos/{owner}/{repo}/issues"
    ...

    class Request(RequestForm[Ok]):
        owner: Annotated[str, Path()]  # fills {owner}
        repo: Annotated[str, Path()]  # fills {repo}
        state: Annotated[str, Query()] = "open"  # ?state=open
        per_page: Annotated[int | None, Query()] = None  # left out when None


ListIssues.Request(owner="octocat", repo="Hello-World", per_page=50)
# GET https://api.github.com/repos/octocat/Hello-World/issues?state=open&per_page=50
```

- **Path fields match placeholders by name.** `Path()` fills the placeholder named like the field, and `Path("id")` names another. Every placeholder needs exactly one path field and every path field a placeholder. `Contract` checks this when the class is defined, because a contract that cannot build its URL is malformed ([decision 25](decisions_log.md) leaves only loose forms to the author).
- **A path field cannot be `None`.** Other fields left as `None` are not sent (§5.4), but a placeholder cannot be left out of the URL. `Contract` rejects a path field whose type allows `None`, such as `Annotated[int | None, Path()]`. A default value is fine.
- **Path values are encoded,** so `"a/b"` is sent as `a%2Fb` and stays one part of the path.
- **Path values of `.`, `..` and an empty string change the URL.** httpx2 reads `.` and `..` as "this folder" and "the folder above", and resolves them before sending. With `url = "/repos/{owner}/{repo}/issues"`, a `repo` of `..` calls `/repos/issues` (checked on httpx2 2.18.1). An empty string changes the URL too: with `url = "/users/{username}"`, a `username` of `""` calls `/users/`, and `Field(min_length=1)` on the path field rejects it. call-contract does not reject any of these values itself ([decision 28](decisions_log.md)), so we recommend checking any path value that comes from your users before you build the request.
- **Query names are the field's name, unchanged.** Unlike header names, query parameter names often contain underscores (`per_page`), so `Query()` keeps them. A name Python cannot spell is given: `Query("page[size]")`. A field with an alias uses the alias (§4.4).
- **A query field left as `None` is not sent.** A list sends the name once per item: `["a", "b"]` in `ids: Annotated[list[str], Query()]` gives `?ids=a&ids=b`. An API that wants one comma-separated value, such as GitHub's `labels=bug,ui`, takes a `str` the caller joins.
- **Values that are not strings are sent in their JSON form,** as header values are: `True` as `true`.
- **Path and query fields are not part of the body.** A request whose fields are all path and query fields sends no body, which suits a `GET`.
- **A query string already in `url`** (e.g. `?version=2`) is kept, and query fields are added after it. httpx2 on its own would drop it when given other query parameters, including defaults set on your httpx2 client, so call-contract combines them itself (checked on httpx2 2.18.1).
- **URLs are often logged** by servers and proxies, and by httpx2 in your own program (§8.1). A secret sent in the URL, such as an API key in a query field or a token in the path, can end up in those logs, and `SecretStr` does not mask it there.

### 5.2 Request headers

A request field marked `Header()` is sent as a header instead of in the body. It is the same marker a response form uses to read a header, so both sides of the call are written the same way ([decision 26](decisions_log.md)):

```python
class GetRepo(Contract):
    method = "GET"
    url = "https://api.github.com/repos/{owner}/{repo}"
    ...

    class Request(RequestForm[Ok | NotModified, RepoNotFound | GitHubError]):
        owner: Annotated[str, Path()]
        repo: Annotated[str, Path()]
        if_none_match: Annotated[str | None, Header()] = None  # sent as the if-none-match header


GetRepo.Request(owner="octocat", repo="Hello-World", if_none_match=etag)
```

GitHub answers `304 Not Modified` if the repository has not changed since the response that gave `etag`, and a form for that is shown in §6.1.

- **The rules of response header fields apply.** The header's name comes from the field, with underscores turned into hyphens, unless it is given, `Header("x-api-key")`, or the field has an alias (§4.4). A header field is required unless it has a default, and its constraints (`Field(pattern=...)`) are checked when the request is built, like any field.
- **Values are sent as text.** A value that is not a string or a list is sent in its JSON form: `30` as `"30"`, `True` as `"true"`. A `datetime` is sent as `2026-10-21T07:28:00Z`, which is not how HTTP writes dates, so a header that needs an HTTP date takes a `str`. A secret field (`SecretStr` or `Secret[...]`, §8) sends its real value but prints masked.
- **A list sends the header once per item,** as a query field does (§5.1), and as a response form reads a repeated header (§6.1).
- **An optional header left as `None` is not sent**, like an optional body field.
- **Header fields are not part of the body.** They are left out of the JSON or form body.
- **They take precedence over the httpx2 client's defaults.** If the httpx2 client has a default header with the same name, the request's value is sent.
- **Headers the httpx2 client adds are not checked.** Default headers, an `auth=` flow and event hooks add headers the contract never sees. An authentication token set on the httpx2 client is therefore not checked by the contract (§8).

### 5.3 Encoding

`encoding` says how the request body is sent. It is `"json"` (the default) or `"form"`, and any other value raises `ContractError` when the class is defined ([decision 53](decisions_log.md)). It has no effect on the response, whose body is always read as JSON (§7.1).

- **JSON:** the request form's body fields are serialised with `model_dump(mode="json", exclude_none=True, by_alias=True)`, so a field with an alias is sent under it (§4.4), and sent as the body.
- **A JSON request whose body fields are all `None` sends `{}`,** because the API still expects a JSON object. A request form with no body fields sends no body, and neither does one whose `Body()` field (§6.7) is `None`.
- **Form:** each body field becomes a form field. Plain values are sent in their JSON form, as in the query string: `True` as `true`. Fields that are not plain values (objects and lists) are sent as JSON strings, which is how Slack expects fields like a modal's `view`. A field that is `None` is left out, as in JSON. A form field has no `null`, so an API that wants an empty value is sent `""`.
- **Secret fields send their real value.** `model_dump(mode="json")` turns a `SecretStr` or `Secret[...]` into `'**********'`, so the client unwraps secret fields with `.get_secret_value()` when it builds the URL, headers and body. This applies at every depth, so a secret inside a nested shape is sent in full too. A login request's `password: SecretStr` is sent in full and never printed.

### 5.4 Leaving fields out and sending null

An optional request field left as `None` is not sent: JSON bodies are serialised with `exclude_none=True`, so the field is left out rather than sent as `null`, and the same holds for form, query and header fields. A path field cannot be `None` (§5.1).

Some APIs need an explicit `null`, for example to clear a value, which is different from leaving the field out. For that, a JSON body field includes the library's `Null` type, and the caller passes `NULL` ([decision 32](decisions_log.md)):

```python
from call_contract import NULL, Null


class UpdateIssue(Contract):
    method = "PATCH"
    url = "https://api.github.com/repos/{owner}/{repo}/issues/{issue_number}"
    ...

    class Request(RequestForm[Ok]):
        owner: Annotated[str, Path()]
        repo: Annotated[str, Path()]
        issue_number: Annotated[int, Path()]
        title: str | None = None
        milestone: int | Null | None = None


UpdateIssue.Request(owner="octocat", repo="Hello-World", issue_number=1, title="Fix login")
# sends {"title": "Fix login"}: the milestone is left alone

UpdateIssue.Request(owner="octocat", repo="Hello-World", issue_number=1, milestone=NULL)
# sends {"milestone": null}: the milestone is removed
```

- **`None` keeps one meaning,** "leave it out", so contracts that never need `null` are unaffected.
- **Only fields that include `Null` accept `NULL`,** so the type checker shows which fields can be cleared, and rejects `NULL` anywhere else.
- **`NULL` works at any depth** of a JSON body, in nested shapes too.
- **Only named fields are left out.** A `None` inside a list, or as a value in a `dict[...]`, is sent as `null`. pydantic's `exclude_none` drops only the fields of a model and the keys of a `TypedDict` (checked on pydantic 2.14.4).
- **Only JSON has `null`.** Form, path, query and header fields cannot include `Null`, and `Contract` rejects one that does when the class is defined.
- **There are two names because one is a type and one is a value.** `Null` goes in the annotation and `NULL` is what the caller passes. Python lets one name do both jobs only for `None` and, from Python 3.15, for objects made with the built-in `sentinel()`. A library's own class cannot do it: passing `Null` itself would pass the class, not a null value.
- **One name later.** Python 3.15's `NULL = sentinel("NULL")` would allow `milestone: int | NULL | None` with a single name, and pyright, mypy and ty already accept it. pydantic cannot yet build a schema for a sentinel, and the library cannot add that support itself, since a sentinel takes no extra attributes and its type cannot be subclassed (checked on Python 3.15.2 and pydantic 2.14.4). Once pydantic supports sentinels, and lets one be written as `null` in JSON, `NULL` becomes one, `Null` is removed, and contracts change `Null` to `NULL` in their annotations. The JSON part matters because request bodies are serialised in pydantic's JSON mode (§5.3), and the open request for sentinel support leaves that mode out (§14).
- **How it works.** `Null` is a small custom pydantic type: it accepts only the `NULL` object and serialises it as `None`. `exclude_none` decides what to drop by the field's value before serialising, and `NULL` is not `None`, so it survives and is written as `null`. A prototype confirmed this, at the top level and inside a nested `TypedDict`, and that type checkers accept `NULL` only where `Null` is allowed (2026-12-14: pydantic 2.14.4, pyright 1.1.414, mypy 2.4.1, ty 1.4.0).

### 5.5 Requests are read-only

A request cannot be changed once it is built ([decision 56](decisions_log.md)). Assigning to one of its fields raises pydantic's `ValidationError`, even if the new value is valid:

```python
request = ListIssues.Request(owner="octocat", repo="Hello-World", per_page=5)
request.per_page = 10  # ValidationError: Instance is frozen
```

pydantic checks a request once, when it is built, and the client does not check it again. If a field could be changed afterwards, an invalid value would be sent with no error. `RequestForm` prevents this by setting pydantic's `frozen=True` as its default.

**To call a paged API, we recommend building a new request for each page.** Every request is then checked:

```python
class ListIssues(Contract):
    method = "GET"
    url = "https://api.github.com/repos/{owner}/{repo}/issues"
    ...

    class Request(RequestForm[Ok]):
        owner: Annotated[str, Path()]
        repo: Annotated[str, Path()]
        page: Annotated[int, Query()] = 1


for page in range(1, 4):
    request = ListIssues.Request(
        owner="octocat", repo="Hello-World", page=page
    )  # a new request each time
    result = client.call(request)
```

- **You can turn it off for a form,** with `frozen=False` on the class statement: `class Request(RequestForm[Ok], frozen=False)`. Its requests can then be changed after they are built, and the changes are sent unchecked. To have pydantic check each new value as it is assigned, add `validate_assignment=True` as well (checked on pydantic 2.14.4).
- **The contents of a field can still change.** `frozen` stops a field being replaced, but not a change inside it, such as `request.tags.append(5)` or an edit to a nested shape. These changes are not checked.
- **We recommend not using `model_copy(update=...)` to change a request.** pydantic does not check the values given to `update`, so an invalid one would be sent. Building a new request checks them.
- **A validator cannot assign to a field.** A `@model_validator(mode="after")` that sets `self.per_page` fails on a read-only form. Use a `@field_validator` that returns the new value, or turn the setting off (checked on pydantic 2.14.4).
- **Success and error forms are not read-only by default.** To make one read-only, set `frozen` in its body, not on the class statement. `class NotFound(ErrorForm, frozen=True)` works when it runs, but pyright and mypy reject it, because `ErrorForm` itself is not read-only. All three type checkers accept this (checked on pydantic 2.14.4, pyright 1.1.414, mypy 2.5.0 and ty 1.4.0):

  ```python
  class NotFound(ErrorForm):
      model_config = ConfigDict(frozen=True)

      message: str
  ```

## 6. Responses

### 6.1 Status and header fields

A field marked `Status()` reads the status code, and a field marked `Header()` reads a header. The marker goes inside `Annotated`, which attaches extra information to a type: type checkers see only the type, and call-contract reads the marker at run time ([decision 10](decisions_log.md)).

```python
from typing import Annotated, Literal
from call_contract import ErrorForm, Header, Status


class RateLimited(ErrorForm):
    status_code: Annotated[Literal[403, 429], Status()]  # from the status code
    retry_after: Annotated[int, Header()]  # from the retry-after header
    message: str  # from the body
```

GitHub sends this when a client hits its secondary rate limit: a 403 or a 429, with a `retry-after` header giving the seconds to wait. A 403 for a missing permission has no `retry-after`, so it does not match.

Status and header fields are ordinary pydantic fields, so they match the way body fields do: a value that fails its type, or a required header that is missing, means the form does not match. After a match they are typed attributes, `err.retry_after` being an `int`. Both can be used on success forms and error forms. A request form can use `Header()` too, where it sends a header instead of reading one (§5.2), but not `Status()`. Neither can be used inside nested shapes.

| To match | Write |
|---|---|
| One status code | `status_code: Annotated[Literal[404], Status()]` |
| Several codes | `status_code: Annotated[Literal[502, 503, 504], Status()]` |
| A range | `status_code: Annotated[int, Status(), Field(ge=400, le=499)]` |
| A header that must be present | `retry_after: Annotated[str, Header()]` |
| A header that may be absent | `retry_after: Annotated[str \| None, Header()] = None` |
| A header with a given value | `content_type: Annotated[str, Header(), Field(pattern=r"^text/html")]` |

- **A success form with no status field matches any 2xx status. If it has one, that field decides** ([decision 6](decisions_log.md)). Each form follows this rule separately, so a contract can list one form for any 2xx and another for the 304 Not Modified that answers a conditional request (§5.2):

  ```python
  class Ok(SuccessForm):  # no status field: any 2xx
      full_name: str


  class NotModified(SuccessForm):
      status_code: Annotated[Literal[304], Status()]  # only a 304


  class Request(RequestForm[Ok | NotModified]): ...
  ```

  | Status field on a success form | Matches |
  |---|---|
  | None | Any 2xx |
  | `Annotated[Literal[200, 304], Status()]` | A 200 or a 304 |
  | `Annotated[int, Status(), Field(ge=200, le=399)]` | 200 to 399 |
  | `Annotated[int, Status()]` | Every status, a 500 included |

- **We recommend not adding a plain `int` status field to a success form just to read the code.** The library allows it, but the form would then accept a 500 whose body fits, and a form with no other fields would accept every response. To read the code safely, use `raw_response.status_code`, which needs no field (§6.4), or limit the field to 2xx with `Field(ge=200, le=299)`.
- **Header names.** Python names cannot contain hyphens, so `Header()` with no name takes the field's name and turns each underscore into a hyphen: `retry_after` reads `retry-after`, and `x_github_request_id` reads `x-github-request-id`. That is the only change made. To call the attribute something else, give the header's name: `reset_at: Annotated[int, Header("x-ratelimit-reset")]`. Header names are matched case-insensitively.
- **Header values are text, converted to the field's type where pydantic can,** by its lax mode rules. For example, `"30"` becomes `30` for an `int` field. They are converted even on a form set to `strict=True`, where body values are not, because a header can never arrive as anything but text.
- **We recommend matching values with a pattern, not a `Literal`.** Header values often carry more than the part that matters (`text/html; charset=utf-8`), so an exact `Literal` would rarely match. A `Literal` suits only a header whose whole value is fixed.
- **pydantic cannot read every header value.** A form with one of these fields does not match, even if the header is there (checked on pydantic 2.14.4):
  - **A date typed as `datetime`.** HTTP writes dates as `Wed, 21 Oct 2026 07:28:00 GMT`, which pydantic does not accept. Type the field as `str` and parse it in your code. A `retry-after` header can hold a date instead of a number of seconds, so `int` suits only an API that always sends seconds.
  - **A number in a `Literal`,** such as `Literal[0]` for GitHub's `x-ratelimit-remaining` header. pydantic compares a `Literal` with the value as it arrived, without converting it, and the text `"0"` is not the number `0`. Write `Literal["0"]` instead.
- **We recommend naming the status field `status_code`.** Any name works, because the marker decides what the field reads. Many APIs have a body field called `status`. A marked field never reads the body, so a clash would not mix up the values, but one name everywhere keeps forms readable.
- **They appear in `model_dump()`** and when the form is printed, like body fields and unlike `raw_response` (§6.4). They are part of what the form describes. We recommend typing a header that holds a secret, such as `set-cookie`, as `SecretStr` (§8.1).
- **A header sent more than once is read by the field's type** ([decision 38](decisions_log.md)). HTTP lets a header repeat, and for most headers the repeats mean the same as one header with the values joined by commas. A `str` field gets httpx2's joined value. A `list[str]` field gets each value separately. `set-cookie` needs the list: a server sends one `set-cookie` per cookie, and cookie values contain commas themselves (`Expires=Wed, 21 Oct 2026`), so once joined they cannot be split back (checked on httpx2 2.18.1):

  ```python
  # the response carries: set-cookie: a=1 and set-cookie: b=2
  cookies: Annotated[list[str], Header("set-cookie")]  # ["a=1", "b=2"]
  cookie: Annotated[str, Header("set-cookie")]  # "a=1, b=2"
  ```

- **Unmarked headers are not extra fields.** `extra=` (§6.6) applies to body keys only, so `extra="forbid"` does not reject a response for carrying headers the form does not name.

### 6.2 Default error forms

The library supplies an error form for each common status code, and tries them for every contract, so a response with one of these codes is recognised even when the contract does not describe it:

| Default form | Status |
|---|---|
| `BadRequest` | 400 |
| `Unauthorized` | 401 |
| `Forbidden` | 403 |
| `NotFound` | 404 |
| `Conflict` | 409 |
| `UnprocessableEntity` | 422 |
| `TooManyRequests` | 429 |
| `InternalServerError` | 500 |
| `BadGateway` | 502 |
| `ServiceUnavailable` | 503 |
| `GatewayTimeout` | 504 |

Each is a subclass of `StatusError`, an `ErrorForm` with a status field and no body fields:

```python
class NotFound(StatusError):
    status_code: Annotated[Literal[404], Status()]
```

`StatusError` itself declares no status field. Each default pins its own code with a `Literal`, and a subclass may not narrow an inherited field's type (§4), so the field cannot be shared. Code holding a `StatusError` reads the code as `raw_response.status_code`.

Having no body fields, a default form matches any body with its status code, JSON or not (§7.1). Like every form, it carries the raw response as `raw_response`, which is how code reads a default form's body. Other status codes are left out on purpose: a response with one of them still raises `UnexpectedResponse` unless the contract describes it.

**They are on by default, as a fallback.** Every contract uses them unless it sets `default_errors = False`, and they are tried only after the contract's own error forms (§7.2).

**They work without being imported.** The client tries them on every call by itself. Import one only when your own code mentions it by name:

```python
from call_contract import NotFound

match client.try_call(GetRepo.Request(owner="octocat", repo="Hello-World")):
    case GetRepo.Ok():
        ...
    case NotFound():
        ...  # the library's form, so it is imported
```

`StatusError` is imported the same way, to handle every default at once with `case StatusError():`.

**To handle a status code your own way, define your own form and list it** ([decision 16](decisions_log.md)). It is an ordinary error form, separate from the default, even if it has the same name:

```python
class GetUser(Contract):
    method = "GET"
    url = "https://api.github.com/users/{username}"

    class Ok(SuccessForm):
        login: str

    class NotFound(ErrorForm):  # yours, not the library's
        status_code: Annotated[Literal[404], Status()]
        message: str

    class Request(RequestForm[Ok, NotFound]):
        username: Annotated[str, Path()]
```

- **Your form needs no import from the library.** You reach it through its contract, `case GetUser.NotFound():`, while `case NotFound():` is the library's form.
- **Your form comes first because it is listed, not because of its name.** A form that is defined but not listed in `RequestForm[...]` is never tried, so the default matches instead.
- **The default still applies when your form does not match.** Here, a 404 without a `message` in its body, such as an HTML page from a proxy, does not fit `GetUser.NotFound`, so it matches the library's `NotFound`.
- **For a whole API, we recommend putting your form in the API's request base** (§4.2). Every contract whose request uses that base then has it. Nesting the form in a base contract does nothing, because your own forms are tried only if they are listed:

  ```python
  class RateLimited(ErrorForm):
      status_code: Annotated[Literal[403, 429], Status()]
      retry_after: Annotated[int, Header()]


  class GitHubRequestForm[S: SuccessForm, E: ErrorForm = Never](
      RequestForm[S, E | RateLimited | GitHubError]
  ):
      pass
  ```

- **To turn them all off,** set `default_errors = False` on a contract. The flag defaults to `True`. A base contract can set it, and the contracts below it inherit the setting.

### 6.3 Retryable errors

An error form can say that the failure it describes is worth retrying, such as a rate limit, by setting `retryable = True` in its body ([decision 31](decisions_log.md)). Here, GitHub's device flow (§4) answers `slow_down` when it is polled too often, with the new number of seconds to wait in `interval`:

```python
class SlowDown(ErrorForm):
    retryable = True
    error: Literal["slow_down"]
    interval: int
```

Retry code can then ask the error instead of listing forms by name:

```python
except CallFailed as failed:
    if failed.error is not None and failed.error.retryable:
        ...                                  # wait and call again
```

- **It defaults to `False`** on every error form, including all the default error forms, even `TooManyRequests` and `ServiceUnavailable`. Whether a failure is worth retrying depends on the API, so the contract's author decides. To mark a status code as retryable, define your own form for it (§6.2).
- **It is a label, not behaviour.** call-contract never retries ([decision 8](decisions_log.md)). It only lets retry code read the answer from the error.
- **It is not a field.** It is a class attribute, typed `bool` on `ErrorForm`, so it is not read from the response and does not appear in `model_dump()`. A body key called `retryable` needs an alias, as `raw_response` does (§6.4).
- **`UnexpectedResponse` has no label**, since no form describes it. Its `error` is `None`, which the check above handles.

### 6.4 The raw response

Every matched form, success or error, carries the response it was matched from as `raw_response` ([decision 19](decisions_log.md)), and so do `CallFailed` and `UnexpectedResponse` (§10.3), so every result and every failure reads the response the same way. It is the `httpx2.Response` itself, so everything httpx2 offers is available. The attributes used most:

| Attribute | Holds |
|---|---|
| `raw_response.status_code` | The status code |
| `raw_response.headers` | The headers, with case-insensitive names |
| `raw_response.content` | The raw body, as bytes |
| `raw_response.text`, `raw_response.json()` | The body decoded as text, or parsed as JSON |
| `raw_response.request`, `raw_response.url` | The request that was sent, and its URL |

This ties calling code to httpx2: code that reads `raw_response` uses httpx2's names, and would change if call-contract moved to another HTTP library.

This is how code reads a response the form does not describe in fields, such as the HTML that GitHub's Markdown endpoint returns, accepted by a success form with no fields:

```python
class RenderMarkdown(Contract):
    method = "POST"
    url = "https://api.github.com/markdown"

    class Rendered(SuccessForm):  # the body is HTML, not JSON
        pass

    class Request(RequestForm[Rendered]):
        text: str


rendered = client.call(RenderMarkdown.Request(text="**Hello**"))
rendered.raw_response.text  # "<p><strong>Hello</strong></p>"
rendered.raw_response.headers["content-type"]
```

`raw_response` is not a pydantic field. The client sets it after matching, by storing the response in the form's `__dict__` under a private name, where pydantic ignores it. `raw_response` is a read-only property that returns it. So it does not appear in `model_dump()`, in JSON output or in the form's printed form, and a response body never reaches a log through them. httpx2 already holds the body in memory, so keeping it costs almost nothing. A form built by hand, as in a test, has no response, and reading its `raw_response` raises an error (§10.3.4).

**Comparing two forms with `==` ignores `raw_response`.** Two forms are equal when they are the same class and hold the same values, including any fields kept by `extra="allow"` (§6.6). So a form matched from a response equals one built by hand with the same values, which keeps tests short (§9.4).

The name `raw_response` is taken, so in the rare case of a body field with that name, the form gives the field another name with an alias: `raw_response_field: Annotated[str, Field(alias="raw_response")]`. A body field called `response`, which some APIs use, needs no alias.

### 6.5 Empty responses

A call whose success response has no body, such as a 204 No Content, uses a success form with no fields. This is the intended way to describe an empty response ([decision 27](decisions_log.md)):

```python
class Done(SuccessForm):
    pass
```

- **The name `Done` is only an example.** The library gives it no special meaning, so call the form whatever suits the call, such as `Deleted`. What matters is that it has no fields.
- **It matches any 2xx response**, whatever its body, because it has no fields that could fail (§7.1).
- **That includes an error sent with a 2xx status.** Success forms are tried first (§7.2), so a form with no fields accepts the error as a success, and your error forms are never tried. If the API can do this, we recommend adding a field that only a real success satisfies, such as a pinned status or a header:

  ```python
  class Deleted(SuccessForm):
      status_code: Annotated[Literal[204], Status()]  # a 200 with an error body does not match
  ```

- **It still carries `raw_response`**, so code can read the status code and headers.
- **To require a value, give it a field.** A call that needs a header of an empty response, such as a `location` header on a 201, adds a header field, so the value is typed and required:

  ```python
  class Created(SuccessForm):
      location: Annotated[str, Header()]
  ```

- **There is no `None` success form.** `RequestForm[None, ...]` is not allowed: a success form with no fields does the same job and keeps `raw_response`.

### 6.6 Response fields a form does not name

By default, a success or error form returns only the fields it names: any other field in the response is dropped. A form can keep or reject those fields instead with pydantic's `extra` setting, given as a keyword on the class statement. This is the library's intended way to control them, and there is no other flag ([decision 13](decisions_log.md)). Request forms use the same setting with a different default (§5).

| Setting | Fields the form does not name | Effect on matching |
|---|---|---|
| None (default, same as `extra="ignore"`) | Dropped | None |
| `extra="allow"` | Kept, in `result.model_extra` and as attributes | None |
| `extra="forbid"` | Rejected | The form fails to validate, so a strict error form matches fewer responses, and a strict success form sends more responses on to the error forms |

```python
class Ok(SuccessForm, extra="allow"):
    full_name: str
    private: bool


repo = client.call(GetRepo.Request(owner="octocat", repo="Hello-World"))
repo.model_extra  # {"id": 1296269, "html_url": "...", ...}: whatever else the response carried
```

Kept fields are untyped (`Any`): type checkers know only the fields a form names. We recommend naming any field that your calling code relies on.

### 6.7 Bodies that are not JSON objects

A form's body fields are the keys of a JSON object, but some APIs answer with a top-level array (`[{...}, {...}]`) or a bare value (`42`). A field marked `Body()` receives the whole body instead, and its type describes it ([decision 33](decisions_log.md)):

```python
class ListIssues(Contract):
    method = "GET"
    url = "https://api.github.com/repos/{owner}/{repo}/issues"

    class Ok(SuccessForm):
        issues: Annotated[list[Issue], Body()]  # the body is a JSON array
        link: Annotated[str | None, Header()] = None  # the next and last pages, if there are more

    class Request(RequestForm[Ok]):
        owner: Annotated[str, Path()]
        repo: Annotated[str, Path()]
        state: Annotated[str, Query()] = "open"


result = client.call(ListIssues.Request(owner="octocat", repo="Hello-World"))
result.issues  # a list[Issue]
```

- **The field can have any type pydantic can validate,** not only `list`:
  - an array: `list[Issue]`, or `tuple[int, str]` for a fixed number of items of set types. The items can be any type, including your own `BaseModel` or `TypedDict`;
  - a bare value: `int`, `str` or `bool`;
  - an object: your own `BaseModel` or `TypedDict`, such as a model from elsewhere, or `dict[str, Rate]` for an object whose keys are data, such as currency codes;
  - a union, such as `Issue | list[Issue]` for an API that returns one item or many.
- **A model with a `Body()` field has no other body fields.** The body is either one value or an object's keys, not both. Status and header fields still work beside it, and on a request so do path, query and header fields. `Contract` checks this when the class is defined.
- **It matches like any field.** A body that fails the field's type fails the form, and the next form is tried (§7.2). An empty body leaves the field unset, so a required `Body()` field does not match an empty response and an optional one takes its default.
- **On a request,** the field's value is sent as the whole JSON body: `items: Annotated[list[Item], Body()]` sends a top-level array. It needs `encoding = "json"`, because a form body is made of `name=value` pairs and a `Body()` value has no name. To send a list or object as a JSON string in a form body, leave out `Body()`: an ordinary `items: list[Item]` field is sent as `items=[...]` (§5.3).
- **The body must still be JSON.** A response that is not JSON can match only forms with no body fields (§7.1), and a `Body()` field is a body field. Describing other kinds of body this way, such as `Annotated[str, Body()]` for plain text, is not in v0 (§2).

### 6.8 Nested JSON

A JSON object or array inside a body is described by the type of the field that holds it. There is no separate syntax for nesting: `labels: list[Label]` says "a list, each item an object with the keys `Label` names" (`Label` is defined in the example below).

pydantic validates the whole body, at every depth, and a failure anywhere fails the whole form. Take this response to a form whose `labels` is a `list[Label]`:

```json
{"number": 1347, "labels": [{"id": 208045946, "name": "bug"}, {"id": 208045947}]}
```

`number` is right and `labels` is a list, but the second label has no `name`. That one missing key, two levels down, means the form does not match at all: there is no partly valid form. The client tries the next form in order (§7.2), and if none matches, raises `UnexpectedResponse`. In return, a form that did match is correct all the way down, so `issue.labels[1]["name"]` is always there.

All of this is plain pydantic behaviour. call-contract adds no nesting rules of its own, so whatever pydantic does with a nested type, a form does too.

**We recommend writing nested shapes as `TypedDict`s at the top of the module.** A `BaseModel` works too (§6.8.1). What is required is that a shape is defined outside the contract and above it, as explained below the example. The contract then holds only its settings, forms and request, and the file reads from the smallest shapes up to the contract ([decision 21](decisions_log.md)):

```python
from typing import Annotated, NotRequired, TypedDict


class Label(TypedDict):
    id: int
    name: str


class ErrorDetail(TypedDict):
    code: str
    message: NotRequired[str]


class CreateIssue(Contract):
    method = "POST"
    url = "https://api.github.com/repos/{owner}/{repo}/issues"

    class Created(SuccessForm):
        number: int
        labels: list[Label]

    class ValidationFailed(ErrorForm):
        message: str
        errors: list[ErrorDetail]

    class Request(RequestForm[Created, ValidationFailed]):
        owner: Annotated[str, Path()]
        repo: Annotated[str, Path()]
        title: str
        labels: list[str] | None = None
```

A shape defined inside the contract does not work. Python does not let one class body see names defined in another, so type checkers reject a form that uses the bare name `Label`. The full name, `CreateIssue.Label`, does not exist until the contract is finished, so it is a definition error (§10.1). Shapes at module level avoid both problems. They must come before the contract: one defined further down the module is a definition error too.

#### 6.8.1 Objects

| JSON | Type | Means |
|---|---|---|
| `{"id": 208045946, "name": "bug"}` | A `TypedDict` | Named keys, each with its own type |
| `{"a": 1, "b": 2}` | `dict[str, int]` | Any keys, every value an `int`: a map, not a record |

In a `TypedDict`:

- **Every key is required** unless marked `NotRequired[...]`, which follows the rules of §4.3.
- **A key can be pinned** with `Literal`, exactly as a form's top-level fields are: `code: Literal["missing_field"]`.
- **A key can be constrained** with `Annotated`: `name: Annotated[str, Field(min_length=1)]`.
- **A `TypedDict` can hold others:** `user: User` inside an `Issue` `TypedDict` describes a deeper object.
- **The validated value is a plain `dict`**, read as `form.labels[0]["name"]`, not `form.labels[0].name`.

Where attribute access or a custom validator (`@field_validator`, `@model_validator`) is wanted, a shape can instead be a pydantic `BaseModel`, also at module level. It is used the same way:

```python
from pydantic import BaseModel, field_validator


class Label(BaseModel):
    id: int
    name: str

    @field_validator("name")
    @classmethod
    def lowercase(cls, value: str) -> str:
        return value.lower()


class Created(SuccessForm):
    number: int
    labels: list[Label]


issue.labels[0].name  # attribute access, not issue.labels[0]["name"]
```

A validator that raises `ValueError` or `AssertionError` fails the shape, and so the whole form, like any other failure. Any other exception, such as a `KeyError` or `TypeError`, is a bug in the validator: pydantic does not catch it, so it stops the match and reaches your code unchanged, and the remaining forms are not tried (checked on pydantic 2.14.4). The same holds for a validator on the form itself.

#### 6.8.2 Arrays

| JSON | Type | Means |
|---|---|---|
| `[1, 2, 3]` | `list[int]` | Any length, every item an `int` |
| `["a", 1]` | `list[str \| int]` | Any length, each item a `str` or an `int` |
| `[{...}, {...}]` | `list[Label]` | Any length, every item matches the `TypedDict` |
| `["retry", 30]` | `tuple[str, int]` | Exactly two items: a `str`, then an `int` |
| `[1, 2, 3]` | `tuple[int, ...]` | Any length, every item an `int` |

- **The list and each item can be constrained:** `Annotated[list[str], Field(min_length=1, max_length=10)]` bounds the length, and `list[Annotated[int, Field(ge=0)]]` bounds each item.
- **Lax mode converts values.** By default pydantic accepts `"30"` where an `int` is expected. A form that must reject that sets `strict=True` (§7.1).
- **`set[...]` does not reject duplicates.** It drops them silently. A list that must not repeat needs a validator.
- **A type constrains every item.** For "at least one item is X", use `AnyItem` (below).

**At least one matching item.** A type describes every item of a list, so it cannot say "at least one item is X". GraphQL needs this: an error form for "not found" should match when any entry in `errors` has the code `NOT_FOUND`, whatever the others say. The library's `AnyItem` marker adds that rule to a list field ([decision 30](decisions_log.md)):

```python
class GraphQLError(TypedDict):
    message: str


class NotFoundCode(TypedDict):
    code: Literal["NOT_FOUND"]


class NotFoundEntry(TypedDict):
    message: str
    extensions: NotFoundCode


class GraphQLNotFound(ErrorForm):
    errors: Annotated[list[GraphQLError], AnyItem(NotFoundEntry)]
```

Every item must match `GraphQLError`, and at least one must also match `NotFoundEntry`. If none does, the form does not match. `AnyItem` only checks the list and does not change its type, so each item keeps only the keys `GraphQLError` names. To read `extensions` in your code, add it to `GraphQLError` too, as an optional key. `AnyItem` runs before pydantic validates the list, because validation drops the keys `GraphQLError` does not name, and `AnyItem` needs them (checked on pydantic 2.14.4).

**Items of several kinds.** Sometimes one list holds different kinds of object. Here, a "created" event has a `name` but a "deleted" event does not, and each item's `type` says which kind it is:

```json
{"events": [{"type": "created", "id": "F1", "name": "report.pdf"},
            {"type": "deleted", "id": "F2"}]}
```

For this, we recommend writing one `TypedDict` for each kind, with a fixed `type` value given by a `Literal`. Then make the field a list of either kind, and set `discriminator="type"` to tell pydantic to look at `type` to decide which kind each item is:

```python
class Created(TypedDict):
    type: Literal["created"]
    id: str
    name: str


class Deleted(TypedDict):
    type: Literal["deleted"]
    id: str


class Ok(SuccessForm):
    events: list[Annotated[Created | Deleted, Field(discriminator="type")]]
```

pydantic reads each item's `type` first and validates the item against the one shape with that value: `"created"` against `Created`, `"deleted"` against `Deleted`. An item whose `type` matches neither fails, and with it the form. A plain `list[Created | Deleted]` would also work, but pydantic would then try each shape in turn, and its error for a bad item would list a failure for every shape rather than the one that applied.

#### 6.8.3 Fields a nested shape does not name

A nested `TypedDict` follows the `extra` setting of the form that holds it, at every depth. A nested `BaseModel` does not: it uses its own setting (checked on pydantic 2.14.4). `strict=True` carries down in the same way.

| The form's setting | Unnamed keys in a nested `TypedDict` | Unnamed keys in a nested `BaseModel` with no setting |
|---|---|---|
| `extra="ignore"` (default on response forms) | Dropped | Dropped |
| `extra="allow"` | Kept | Dropped |
| `extra="forbid"` (default on request forms) | Rejected | Dropped |

To reject unnamed keys in one `TypedDict` whatever the form's setting, declare it closed: `class Label(TypedDict, closed=True)` (PEP 728, new in Python 3.15). The full response body, at every depth, is always in `raw_response.content`.

#### 6.8.4 Requests

Nested shapes in a request form are serialised with it. JSON bodies become nested JSON, and `exclude_none=True` drops fields left as `None` inside nested shapes too, but not a `None` inside a list or a `dict[...]` (§5.4). Form bodies send each nested object or array as a JSON string (§5.3).

#### 6.8.5 Inline shapes later

[PEP 764](https://peps.python.org/pep-0764/) proposes inline typed dictionaries, `labels: list[TypedDict[{"id": int, "name": str}]]`, which would let a shape be written where it is used. On 2026-12-14 it is still a draft, and Python 3.15 does not include it. If it is accepted, contracts can use it with no change to call-contract, provided pydantic supports it.

## 7. Matching a response

### 7.1 Reading the body

Before matching, the client reads the body once. If the body starts with a UTF-8 byte order mark, three invisible bytes that some servers add, the client removes the mark first, because pydantic rejects JSON that starts with one (checked on pydantic 2.14.4). `raw_response.content` still holds it. What is left is one of these:

- **Empty** (a 204 No Content, or any response with no content): an empty body carries no keys, so it is validated as an empty object, `{}`. Required body fields fail and optional ones take their defaults, by the same rules as a body that simply leaves them out ([decision 27](decisions_log.md)). So:
  - a form whose body fields are all optional, or that has none, matches an empty response, as `Done` and `Created` do (§6.5);
  - a form with a required body field does not match, and the next form is tried.
- **JSON:** the client tries to parse every body that is not empty as JSON, whatever its `content-type` header says, because many APIs label JSON wrongly or not at all ([decision 39](decisions_log.md)). A body that parses is validated by pydantic's JSON rules ([decision 50](decisions_log.md)). The difference shows on a form set to `strict=True`: JSON has no date type, so a `datetime` field still accepts a date sent as text, while an `int` field rejects `"30"` (checked on pydantic 2.14.4). JSON that is not an object, such as an array, a bare value or `null`, has no keys to read, so it never matches a form with named body fields, even if they are all optional. A `Body()` field (§6.7) or a form with no body fields can match it.
- **Anything else** (a body that does not parse as JSON, such as an HTML error page from a proxy or plain text, or JSON that is not in UTF-8, the encoding the JSON standard requires): the body cannot be validated. Only forms with no body fields can match. Status and header fields still apply, so these are forms like a success form with no fields, for a call whose success response is not JSON, or an error form such as the default error forms. Otherwise the response is unexpected.

A form is validated against one input built from the response: each status and header field takes its value from the status code or its header, a `Body()` field takes the whole body, and every other field takes the body key of its alias, or of its name if it has no alias (§4.4).

A status or header field never reads the body, so a body key with the same name does not affect it. GitHub, for example, repeats the status as text in its error bodies, under the key `status`. A status field named `status`, rather than the `status_code` we recommend (§6.1), still reads the HTTP status. To read that key as well, add a second field with a different name and an alias. Each field then gets its own value:

```python
class RepoNotFound(ErrorForm):
    status: Annotated[Literal[404], Status()]  # 404, from the HTTP status
    body_status: Annotated[str, Field(alias="status")]  # "404", from the body {"status": "404"}
```

- **The second field needs its own name.** If both are called `status`, the second definition overwrites the first, as with any name in a Python class. The form is then left with one field, which reads the body, and the status is no longer checked.
- **If no field asks for the body key, it is ignored,** whatever the form's `extra` setting (§6.6): `extra="allow"` does not keep it, and `extra="forbid"` does not reject it. `raw_response` still holds it.

### 7.2 Order

The client then decides what the response is, always in this order, and the first rule that matches wins. The order never changes and cannot be configured ([decision 6](decisions_log.md)).

1. **The success forms, in the order `RequestForm` lists them.** Most contracts have one. If the status is one the form can match, and the response validates against the form, it is a success. A form with no status field can match any 2xx status. If it has one, that field decides (§6.1). A loose success form can swallow errors: GitHub's device flow (§4) sends its errors with a 200, so if `PollToken`'s success form made `access_token` optional, a `{"error": "slow_down"}` body could validate as a success. Describing the success form precisely is the contract author's job.
2. **The contract's own error forms, in the order `RequestForm` lists them.** An error form matches when all its fields validate: its status and header fields against the status code and headers, and the rest against the body. We recommend listing specific forms before general ones: `RepoNotFound | GitHubError`. The library accepts the reverse, but `GitHubError` would then match first.
3. **Default error forms**, unless the contract sets `default_errors = False` (§6.2). Each matches one status code, so their order among themselves does not matter.
4. **Otherwise, unexpected.** The client raises `UnexpectedResponse`, an exception carrying the raw response as `raw_response`, like every form (§6.4), and the reason each form failed as `mismatches` (§10.3.2), so you can see what arrived and why nothing matched. A contract is meant to describe every response the caller expects, so a response that matches no form is treated as a gap in the contract, not as a result ([decision 14](decisions_log.md)). Only `try_call` with `allow_unexpected=True` returns it instead (§9).

An error form with no status field can match any status code. Most error forms need none: the errors of GitHub's device flow are told apart by the body alone, and a GraphQL error form whose model requires a non-empty `errors` list matches whatever the status.

## 8. Credentials

call-contract holds no credentials and knows no authentication schemes. Every API proves identity differently: bearer tokens, API keys in headers or query strings, short-lived JWTs, signed requests, OAuth tokens that expire. Supporting them all would never end, and it would put secrets into contract classes, which are static definitions you might share or publish.

- **We recommend keeping the value in your httpx2 client:** set it as a default header (`httpx2.Client(headers={"Authorization": f"Bearer {token}"})`), or with httpx2's own `auth=` support for anything that must be computed per request.
- **The contract does not check it.** Headers the httpx2 client adds are never seen by the contract (§5.2). A contract that must check a token's format declares it as a request header field holding a secret (§8.1 shows how to write the format check), and callers then pass the token with each request instead of setting it on the httpx2 client.

### 8.1 Secrets in responses

Responses can carry secrets too: a session cookie in a `set-cookie` header, or an access token in the body of an OAuth token response. A form's fields, whether body, status or header fields, are ordinary pydantic fields. They appear when the form is printed, in `model_dump()` and in JSON output, so **a secret held in a plain `str` field reaches any log that records the form.**

**call-contract does not guess which fields hold secrets.** It keeps no list of secret header names or field names, and masks nothing on its own ([decision 23](decisions_log.md)). Marking a field as secret is always the contract author's job: type it as pydantic's `SecretStr`. It prints and serialises as `'**********'`, and code reads the value with `.get_secret_value()`:

```python
from pydantic import SecretStr


class TokenIssued(SuccessForm):
    access_token: SecretStr
    session: Annotated[SecretStr, Header("set-cookie")]


issued = client.call(GetToken.Request(code=code))
print(issued)  # access_token=SecretStr('**********') ...
issued.access_token.get_secret_value()  # the real token
```

Four other places could show a secret:

- **A path or query field.** A request field marked `Path()` or `Query()` (§5.1) is sent in the URL, and URLs are routinely written to the logs of the server, and of any proxy or gateway in between. `SecretStr` masks the value when the form is printed and in an `UnexpectedResponse`'s message (§10.3.2), but not in those logs. httpx2 also logs the full URL of every request in your own program, at the `INFO` level, including any password in the `base_url` and any API key set as a default query parameter (checked on httpx2 2.18.1). To stop that, raise the level of its logger: `logging.getLogger("httpx2").setLevel(logging.WARNING)`. We recommend sending secrets in a header or the body where the API allows it.
- **A request field that fails validation.** By default, pydantic's `ValidationError` prints the values that were passed in. A secret passed as a plain string has not become a `SecretStr` yet, so it would be printed unmasked, even when the mistake is in another field: if a required field is missing, pydantic prints every value that was passed (checked on pydantic 2.14.4).
  - **Request forms hide these values by default** ([decision 55](decisions_log.md)). `RequestForm` sets pydantic's `hide_input_in_errors=True`, so the printed error names each field and what was wrong with it, but not the value. To show values while debugging, turn it off for a form: `class Request(RequestForm[Ok], hide_input_in_errors=False)`.
  - **The setting covers only the printed error.** The list returned by the error's `errors()` method still holds the values. If your code logs that list, we recommend calling `errors(include_input=False)`, which leaves them out.
  - **Changing a field of a read-only request still prints the new value.** `request.token = "abc"` raises pydantic's `Instance is frozen` error (§5.5), which shows `abc` whatever this setting is (checked on pydantic 2.14.4). Assigning a `SecretStr` avoids this: `request.token = SecretStr("abc")` prints `'**********'`. Typing the field as `SecretStr` is not enough, because pydantic never converts the string it rejects. The library leaves this error as it is, because the line fails every time it runs, so the mistake is normally found during development.
  - **A secret with a format check** needs pydantic's generic `Secret` type, since `SecretStr` does not accept `pattern`: `Annotated[SecretStr, Field(pattern=...)]` raises `TypeError` on every request built, valid or not. Write `Secret[Annotated[str, StringConstraints(pattern=r"^Bearer ")]]` instead, which checks the format and masks the value like `SecretStr`. A malformed but real token then fails the check and appears in the error's `errors()` list, and so does one that fails a length constraint such as `Field(min_length=20)`, which `SecretStr` does accept.
  - **In general, we recommend not adding format or length checks to secrets.** A plain `SecretStr` is simpler, and a malformed token is still rejected by the API it is sent to.
- **A field kept by `extra="allow"`.** Fields a form does not name have no type, so they cannot be marked secret, and they are shown when the form is printed, including in `CallFailed`'s message (§10.3.1). We recommend naming any field that may hold a secret in the form, typed `SecretStr`.
- **An unexpected response.** By default its message leaves out the headers and body (§10.3.2), since no form has matched to say which values are secret. With `response_in_message=True`, it holds every header and the whole body, secrets included, so we recommend turning it on only where that is safe, such as in development. The response itself stays available on `raw_response`, which is never printed. The errors in `mismatches` do show the values that failed, so we recommend not logging them where secrets or personal data must stay out of the logs.

## 9. Calling

A `Client` runs a contract with one of two methods. Both build, send and match in the same way (the steps in §9.3). They differ only in what happens when an error form matches:

| | Success | Error form matched | Unexpected response |
|---|---|---|---|
| `call` | Returned | Raised, as `CallFailed` holding the form | Raised, as `UnexpectedResponse` |
| `try_call` | Returned | Returned | Raised, unless `allow_unexpected=True` |

`allow_unexpected` defaults to `False`.

### 9.1 The two clients

Every call uses two different clients. You create both, and give the httpx2 client to call-contract's `Client`:

```python
import httpx2
from call_contract import Client

github = httpx2.Client(
    base_url="https://api.github.com", timeout=5
)  # httpx2's client: sends requests
client = Client(http_client=github)  # call-contract's client: runs contracts
```

| | call-contract's `Client` | `httpx2.Client` |
|---|---|---|
| **Job** | Turns a request form into an HTTP request, and matches the response to a form | Sends the HTTP request over the network, and receives the response |
| **Knows about contracts** | Yes | No |
| **Methods you call** | `call` and `try_call` | None: call-contract's `Client` uses it for you |
| **Gives back** | A success or error form | An `httpx2.Response`, which the form carries as `raw_response` (§6.4) |
| **Settings** | `http_client`, which is required, and `response_in_message`, which defaults to `False` (§10.3.2) | Timeouts, authentication (§8), `base_url` (§4.1), default headers, redirects and everything else about sending |
| **Closing** | Nothing to close | You close it |

**In this document, "the client" means call-contract's `Client`.** httpx2's is always called "the httpx2 client". In your code, we recommend naming each httpx2 client after its API, like `github` above. Both classes are called `Client`, so we also recommend importing httpx2 as a module and writing `httpx2.Client`.

You own the httpx2 client ([decision 44](decisions_log.md)):

- **You create and set it up.** call-contract has no settings of its own for timeouts and the rest, and none that change them for one contract or one call.
- **You close it,** usually with a `with` block, as below. call-contract never closes it.
- **One httpx2 client can serve every contract of one API,** sharing its pooled connections.
- **Warning: we recommend a separate httpx2 client for each API.** An httpx2 client sends its default headers with every request, whatever the host. If they hold your GitHub token and you call a contract whose absolute `url` belongs to another company, that company receives the token (checked on httpx2 2.18.1). call-contract does not check for this.
- **Redirects are not followed by default.** httpx2's `follow_redirects` defaults to `False`, so a 301 or 302 response is matched like any other and, unless a form describes it, raises `UnexpectedResponse`. Set `follow_redirects=True` on your httpx2 client to follow them (checked on httpx2 2.18.1).

```python
with httpx2.Client(base_url="https://api.github.com", follow_redirects=True) as github:
    client = Client(http_client=github)
    repo = client.call(GetRepo.Request(owner="octocat", repo="Hello-World"))
```

### 9.2 Which method to use

Both methods work for any call. We recommend:

- **`call` when failure is exceptional.** Most code only wants the success and lets failures rise to a handler higher up, such as a web framework's error page or a job runner's retry. `call` returns exactly the success form, typed as such, so the calling line needs no checks.
- **`try_call` when failure is a normal outcome handled on the spot**, such as showing "repository not found". It returns every result typed precisely (§11), so the type checker can catch a forgotten case in a `match`. To get this check, end the `match` with `case _: assert_never(result)`, from Python's `typing` module: pyright, mypy and ty then report any result you have not handled. Without that line, none of them does by default (checked on pyright 1.1.414, mypy 2.4.1 and ty 1.4.0). An exception cannot give this: an `except` clause carries no static type, so `CallFailed.error` can only be typed as any error form.

With only `call`, there would be no typed, exhaustive handling of error forms. With only `try_call`, every call site would need a check just to reach the success. The pair works like `dict[key]`, which raises, and `dict.get(key)`, which returns: one operation, two ways of receiving its result.

### 9.3 Examples

```python
from typing import assert_never

import httpx2
from call_contract import CallFailed, Client, StatusError

github = httpx2.Client(headers={"Authorization": f"Bearer {token}"}, timeout=5)
client = Client(http_client=github)
request = GetRepo.Request(owner="octocat", repo="Hello-World")

# Raise on an error form
try:
    repo = client.call(request)  # typed as GetRepo.Ok
except CallFailed as failed:
    match failed.error:  # an error form, or None
        case GetRepo.RepoNotFound():
            ...
        case _:
            raise  # includes UnexpectedResponse

# Or return it
result = client.try_call(request)
# typed as GetRepo.Ok | GetRepo.RepoNotFound | GitHubError | StatusError
match result:
    case GetRepo.Ok():
        ...
    case GetRepo.RepoNotFound():
        ...
    case GitHubError() | StatusError():
        ...
    case _:
        assert_never(result)  # a type error if a case above is missing

# Return unexpected responses too, instead of raising them
result = client.try_call(request, allow_unexpected=True)
# typed as GetRepo.Ok | GetRepo.RepoNotFound | GitHubError | StatusError | UnexpectedResponse
```

`UnexpectedResponse` is a subclass of `CallFailed`, so `except CallFailed` catches it too. Its `error` is `None`, because no error form matched. Catch it on its own, before `CallFailed`, to treat a gap in the contract differently from a described failure:

```python
from call_contract import UnexpectedResponse

try:
    repo = client.call(request)
except UnexpectedResponse as unexpected:
    ...  # unexpected.raw_response.status_code, .headers, .content
except CallFailed as failed:
    ...  # failed.error is an error form
```

In the `try_call` example without the flag, an unexpected response is raised, not returned, and nothing catches it.

Both methods take the same steps:

1. **Find the contract.** The request's class leads to its contract, and so to the method, URL, encoding and forms. A request with no contract to call raises `ContractError`, and nothing is sent (§10.3). pydantic has already validated the request when it was built, and the client does not check it again (§5.5).
2. **Build it.** The client builds the HTTP request with the httpx2 client's `build_request`: the path and query fields in the URL, the body fields as the body, encoded as the contract says, and the header fields as headers, merged over the httpx2 client's default headers.
3. **Send** it through the httpx2 client.
4. **Match** the response (§7).
5. **Return or raise.**
   - A response that matches no form raises `UnexpectedResponse` from both methods.
   - `call` returns the success, and raises `CallFailed`, holding the error form, when an error form matched.
   - `try_call` returns the success or error form that matched. With `allow_unexpected=True`, it also returns an `UnexpectedResponse` instead of raising it.

### 9.4 Testing code that makes calls

We recommend testing through httpx2's `MockTransport` ([decision 43](decisions_log.md)). It runs the real client against a canned response: the request is built and encoded, the response is matched, and the result is a real form with a real `raw_response`. The contract is tested too, so a form that is too loose or a wrong field name fails the test.

```python
def handler(request: httpx2.Request) -> httpx2.Response:
    return httpx2.Response(
        404, json={"message": "Not Found", "documentation_url": "https://docs.github.com/rest"}
    )


client = Client(http_client=httpx2.Client(transport=httpx2.MockTransport(handler)))
result = client.try_call(GetRepo.Request(owner="octocat", repo="no-such-repo"))
assert result == GetRepo.RepoNotFound(message="Not Found")  # raw_response is not compared (§6.4)
```

Replacing `client.call` with a fake that returns a form built by hand, such as `GetRepo.Ok(full_name="octocat/Hello-World", private=False)`, skips the contract, and the form has no `raw_response` (§10.3.4).

## 10. Errors

This section gathers every error call-contract raises, and the unhappy paths it leaves to other code.

| When | Error | Raised by |
|---|---|---|
| A contract's class is defined | `ContractError` | `Contract` (§10.1) |
| A request is built | pydantic's `ValidationError` | pydantic (§10.2) |
| A request with no contract to call is passed to the client | `ContractError` | The client (§10.3) |
| An error form matches, in `call` | `CallFailed` | The client (§10.3.1) |
| A form's validator raises anything but `ValueError` or `AssertionError` | That exception, unchanged | The validator (§6.8.1) |
| No form matches | `UnexpectedResponse` | The client (§10.3.2) |
| httpx2 cannot build or send the request, or gets no answer | httpx2's own exceptions, or `UnicodeEncodeError` for a header | httpx2 (§10.3.3) |
| `raw_response` is read on a form built by hand | `AttributeError` | The form (§10.3.4) |

### 10.1 Definition errors

`Contract` checks each contract when its class is defined, so a broken contract fails when its module is imported, not on its first call. Each check raises `ContractError`, a subclass of `TypeError`, with a message that names the contract, says what is wrong and how to fix it ([decision 46](decisions_log.md)). Code that catches `TypeError` still catches it. The checks:

- **Required settings:** `method`, `url` and `Request` exist, set on the contract or inherited from another contract. A class marked `base=True` skips this check (§4.1).
- **Bases:** `Request` subclasses `RequestForm`, and neither it nor any base it is built on inherits from more than one subclass of `RequestForm` (§4.2). This is checked first, before the forms are read.
- **Parameters:** every type parameter with no default is filled in, at every layer and inside every generic form, and no default leads back to itself (§4.2). A generic form whose parameter is filled with `Never` raises if pydantic cannot build it (§4.2).
- **Aliases** ([decision 65](decisions_log.md)): no `type` alias in the list leads back to itself, as in `type Errors = Errors | NotFound`. An alias that names itself inside a form's brackets passes, unless it has type parameters. An alias inside a form's brackets declares every type parameter it uses. An alias with type parameters is not given more values than it has parameters, and every parameter that the alias uses is filled in or has a default (§4). The number of values is checked before the alias's definition is read. So if the definition also uses a class that is not defined, the error is about the extra values, because they are wrong whatever the definition holds.
- **Forms:** each form is written as the class itself, not as its name in quotes (§4). `Request` lists at least one success form, each success form subclasses `SuccessForm`, and each error form subclasses `ErrorForm` (§4). No form subclasses both. Anything else in the list fails this check, such as `list[Ok]`, `Annotated[Ok, ...]` or the `None` in `Ok | None`. `RequestForm[None, ...]` fails with a message pointing to a success form with no fields (§6.5).
- **One contract per request:** `Request` is not a class that already belongs to another contract (§4). The message says to write a subclass. An inherited `Request` passes, because the library copies it.
- **`encoding`:** it is `"json"` or `"form"` (§5.3).
- **Inherited classes:** the contract does not define a form or `Request` with the same name as one it inherits (§4).
- **Path fields:** every `{placeholder}` in `url` has exactly one path field, and every path field a placeholder (§5.1). A class marked `base=True` skips this check too, since its `url` and `Request` may be set further down. No path field's type allows `None`.
- **Types defined before the contract** ([decision 49](decisions_log.md)): every type a form's fields use, such as a `TypedDict`, is defined above the contract or imported. So is every class named by a `type` alias (§4), or by a type parameter's default, as in `[E: ErrorForm = NotFound]`, when that alias or default is used. Python reads both only when asked, so a missing class would otherwise raise a plain `NameError` that does not name the contract (checked on Python 3.15.2). A default that is not used, because its parameter is filled in, is not checked. The message names the missing type and says to move it above.
- **Markers on the right side** ([decision 41](decisions_log.md)): `Status()` only on success and error forms; `Path()` and `Query()` only on request forms; `Header()` and `Body()` on any form; and none of these five inside a nested shape (§6.1). `AnyItem()` is not limited: it works at any depth (§6.8.2).
- **`Body()`:** a form with a `Body()` field has no other body fields, and a request form with one uses `encoding = "json"` (§6.7).
- **`Null`:** only JSON body fields may include it, not form-encoded body fields or path, query and header fields (§5.4).
- **Reserved names:** no field's Python name is `raw_response` or `retryable`. This checks the form's own field names, not the response: a response may carry keys with these names, and a form that wants one reads it through a field with another name and an alias (§6.4).

The checks stop at contracts that cannot work. Forms that work but match too much, such as a success form that accepts error bodies, and body fields on a `GET`, are the contract author's to get right ([decisions 25 and 42](decisions_log.md)).

### 10.2 Errors when building a request

A request form is a pydantic model, so building one with a missing or invalid field raises pydantic's `ValidationError`, and nothing is sent (§4.3). call-contract does not wrap it. The printed error leaves out the rejected values, because they can be secrets, but its `errors()` list still holds them (§8.1). Assigning to a field of a request that is already built raises `ValidationError` too, because requests are read-only by default (§5.5). That error does print the new value, unless it is a `SecretStr` (§8.1).

### 10.3 Errors when calling

A request can be valid and still have no contract to call: its class was defined outside any contract, even as a subclass of a contract's `Request`, or belongs to a contract marked `base=True`. Both methods then raise `ContractError` before anything is sent, with a message that names the request's class and says to define it inside a contract ([decision 46](decisions_log.md)).

#### 10.3.1 `CallFailed`

`call` raises `CallFailed` when an error form matches. It holds the form as `error`, and the response as `raw_response`, the same object as `error.raw_response` ([decision 45](decisions_log.md)). Its message is the contract's name and the form as it prints, with its defined fields, and with any fields it keeps when set to `extra="allow"` (§6.6):

```
GetRepo: RepoNotFound(message='Not Found')
```

Fields typed `SecretStr` are masked, as whenever a form is printed. Kept extra fields have no type, so they are never masked (§8.1).

`UnexpectedResponse` has `raw_response` too, so one handler can read the response of any failure without checking whether `error` is `None`:

```python
except CallFailed as failed:
    failed.raw_response.status_code          # works for an UnexpectedResponse too
```

#### 10.3.2 `UnexpectedResponse`

Both methods raise `UnexpectedResponse` when no form matches, unless `try_call` is given `allow_unexpected=True`. It is a subclass of `CallFailed` whose `error` is `None` (§9.3). It holds the response as `raw_response`, and why each form failed as `mismatches` ([decision 37](decisions_log.md)):

```python
unexpected.mismatches
# {GetRepo.Ok: ValidationError(...), GetRepo.RepoNotFound: ValidationError(...)}
```

- **`mismatches` maps each form tried to pydantic's `ValidationError` for it,** in the order the forms were tried (§7.2). Each error lists every failure with where it was, what was wrong and the value that failed.
- **A body that is not JSON is recorded with pydantic's own error.** If a proxy answers with an HTML page, each form with body fields has the error `Invalid JSON: expected value at line 1 column 1`, whose code is `json_invalid` (checked on pydantic 2.14.4). The failure belongs to the whole body, not a field, so the message shows only the code: `GetRepo.Ok: json_invalid`. A failure from a form's `@model_validator` belongs to no field either, and is shown the same way: `GetRepo.Ok: value_error`.
- **Forms whose status field rejected the status are left out,** whatever else failed. Such a form is not listed, so the default error forms for other codes do not crowd out the useful entries. A success form is not listed when the status is not one it can match (§6.1), since it was not tried.
- **`mismatches` can be empty.** This means that no form covers the response's status: for example, a 418 when the contract has only a success form. The message then gives the method, URL and status, and lists no forms.

**What the message shows.** By default, an `UnexpectedResponse`'s message holds the request's method, the URL as the contract defines it, the response's status, and for each form in `mismatches` the top-level fields that failed, with pydantic's error code:

```
GET https://api.github.com/repos/octocat/Hello-World returned 200, and no form matched:
  GetRepo.Ok: private (missing)
  GetRepo.RepoNotFound: message (missing)
  GitHubError: message (missing), documentation_url (missing)
```

Here the API answered with a repository that had no `private` key, which the success form requires.

The message shows only top-level field names and error codes because the rest of pydantic's detail can hold response data: a map keyed by email address puts the address in the failure's location, a key rejected by `extra="forbid"` is named in it, and a discriminated union's description repeats the tag that arrived (checked on pydantic 2.14.4). A key rejected by `extra="forbid"` is shown as "an unnamed field". The headers and body are left out, because responses can carry secrets and personal data, and no form has matched to say which values are secret. Tracebacks and log lines often end up in outside services, where a leaked value cannot be taken back.

The client can include the whole response in the message:

```python
client = Client(http_client=github, response_in_message=True)  # the default is False
```

The message then also holds every header, the full body, never cut short, and each failure's full location and description, so a traceback or log line shows exactly what arrived. This is what a contract's author needs to add a missing form, so it suits development, and APIs whose responses are known to carry no secrets.

- **No other exception is attached to it.** Python prints an exception's cause above it in a traceback, and pydantic's `ValidationError`s print the values that failed. If one were attached, the traceback would show the response data that the message leaves out. The errors are available only through `mismatches`.
- **The flag changes only the message.** Whatever its setting, the exception carries the whole response as `raw_response`, for code that handles it or logs it on purpose.
- **The URL shows only what the contract defines:** its `url`, with the request's path and query fields filled in. Anything that comes from the httpx2 client is left out, because it can hold an API key or a password: the `base_url`, a username or password in it, and default query parameters. So a contract with the relative `url` `/repos/{owner}/{repo}` is shown as `GET /repos/octocat/Hello-World`, with no host.
- **Secret path and query values are masked in it.** The client knows which of the request's path and query fields are typed as secrets (§8.1), and writes `**********` in place of their values: `/bot{token}/send` is shown as `/bot**********/send`.
- **Both rules hold whatever `response_in_message` is set to.** `raw_response.request.url` holds the full URL as it was sent, secrets included, so we recommend not logging it.

#### 10.3.3 Errors from httpx2

Transport failures, such as timeouts and connection errors, are httpx2's own exceptions, and they propagate unchanged ([decision 9](decisions_log.md)). call-contract never wraps them and never retries.

A request can also pass its form's checks and still be one that httpx2 cannot build or send. These errors propagate unchanged too (checked on httpx2 2.18.1):

| Cause | Error |
|---|---|
| A relative `url`, and an httpx2 client with no `base_url` (§4.1) | `httpx2.UnsupportedProtocol` |
| A URL that is too long | `httpx2.InvalidURL`, which is not a subclass of `httpx2.HTTPError` |
| A header value with characters outside ASCII, such as `é` | Python's `UnicodeEncodeError` |
| A header value with a line break in it | `httpx2.LocalProtocolError`. The request is not sent, so a value from your users cannot add a header of its own |

#### 10.3.4 Forms built by hand

Reading `raw_response` on a form that was not matched from a response, such as one built by hand in a test, raises `AttributeError`, as Python does for any attribute that was never set. The message says the form was not built from a response, and recommends `MockTransport` (§9.4).

## 11. Typing

`RequestForm`'s type parameters let type checkers follow a call:

- `client.call(GetRepo.Request(...))` is typed as returning `GetRepo.Ok`;
- `client.try_call(GetRepo.Request(...))` is typed as returning `GetRepo.Ok | GetRepo.RepoNotFound | GitHubError | StatusError`;
- `client.try_call(GetRepo.Request(...), allow_unexpected=True)` is typed as returning `GetRepo.Ok | GetRepo.RepoNotFound | GitHubError | StatusError | UnexpectedResponse`.

A contract whose request is `RequestForm[Ok]` has no error forms of its own, so its `try_call` is typed as returning `Ok | StatusError`.

`try_call` is declared twice for type checkers, so they know whether it can return an `UnexpectedResponse`. The first declaration covers a call that leaves `allow_unexpected` out or writes it as `False`. The second takes any `bool`, and its result includes `UnexpectedResponse`. It covers `True`, and also a flag passed as a variable, whose value type checkers cannot tell. The second must take `bool` rather than only `True`, because mypy otherwise rejects a call that passes a variable (checked on mypy 2.4.1).

The default error forms are not listed in `RequestForm`, so they appear in these types as their shared base, `StatusError`. Your own form for a status code is listed, so it appears by name. Type checkers cannot see `default_errors = False`, so a contract that turns the defaults off is still typed with `StatusError`. That type is wider than needed but never wrong: a branch handling `StatusError` is simply never taken.

The results are listed on the request, not the contract, because type checkers can only read them there. A type checker can read `Ok` from a request's `RequestForm[Ok, ...]` base, but it cannot look inside a contract class passed to a call to find a nested class called `Ok`. The client uses the same list while running: pydantic records the forms named in `RequestForm[...]`, and the client reads them from there to know which forms to try. So each form is listed only once, and that one list serves both the type checker and the client.

Exceptions cannot carry a static type in an `except` clause, so `CallFailed.error` is typed as any error form or `None` (`None` on an `UnexpectedResponse`). If you want the checker to make your code handle every error form, we recommend `try_call`.

People using call-contract will check their code with whichever static type checker they prefer, so the library's types are tested against the three most common: pyright (which also powers VS Code's Pylance extension), mypy and ty. The tests use `assert_type` to confirm that each checker infers the return types above. The library's own code is checked with ty only, because pyright and mypy do not report errors inside an installed library. A prototype of this design passed all three checkers (2026-12-14, pydantic 2.14).

## 12. Dependencies and layout

Runtime dependencies are **pydantic v2** and **httpx2**, and nothing else. httpx2 is Pydantic's maintained continuation of httpx, with the same API under a new import name ([decision 22](decisions_log.md)). httpx2 2.18.1 was checked on Python 3.15.2: it installs, and provides `MockTransport`, `build_request` and `AsyncClient`, which §9, the tests and a later async client rely on.

**Python versions.** v0 is designed for Python 3.15, the current release. Once it works there, the floor is lowered as far as it will go, to reach more users ([decision 29](decisions_log.md)). What the design uses, and where it limits that floor:

| Feature | Needs | Can go lower with |
|---|---|---|
| Generic class syntax (`class RequestForm[S, E]`) | 3.12 | `TypeVar` and `Generic` |
| A default type parameter (`E: ErrorForm = Never`) | 3.13 | `typing_extensions.TypeVar(default=...)` |
| Nested shapes written with `typing.TypedDict` (§6.8) | 3.12, a pydantic rule | `typing_extensions.TypedDict` |
| Forms named with a `type` alias (§4) | 3.12 | `typing_extensions.TypeAliasType` |
| Closed `TypedDict`s (§6.8.3), used only in contracts that choose them | 3.15 | `typing_extensions.TypedDict` |
| httpx2 | 3.11 | Nothing |

Your own code uses the first two only if it defines an API request base (§4.2), the third if a contract has nested `TypedDict`s, and the fourth only if one is declared closed. Otherwise they affect only how the library is written.

```
src/call_contract/
  __init__.py        # public exports only
  py.typed           # empty; tells type checkers that the library ships its own types. Without it, mypy ignores them
  contract.py        # Contract: definition checks, linking a request to its contract
  forms/
    __init__.py      # re-exports RequestForm, SuccessForm and ErrorForm
    match.py         # find_matching_form: the order of §7, reading the body and choosing the form; never imports httpx2
    models.py        # RequestForm, SuccessForm and ErrorForm
    read.py          # get_forms: reading a request's success and error forms back from RequestForm[...]
  default_errors.py  # StatusError and the default error forms
  markers.py         # Status, Header, Path, Query, Body and AnyItem
  null.py            # Null and NULL
  client.py          # Client: build the HTTP request, send it, hand the response to matching, return or raise
  exceptions.py      # ContractError, CallFailed, UnexpectedResponse
tests/
  unit/              # mirrors src/; every collaborator mocked
  integration/       # mirrors src/; the real code run together, with httpx2.MockTransport
```

### 12.1 A transport-neutral core

Only `client.py` sends through httpx2. Matching takes plain values (a status code, every header name with all its values and the raw body bytes) rather than an `httpx2.Response`, and the client attaches the `httpx2.Response` to the result as `raw_response` only after matching. This costs nothing in v0, and it keeps two later additions small:

- **An async client** (§2) reuses matching unchanged and differs only in sending.
- **Other transports.** The core idea, one class describing a request and every response it can get, is not specific to HTTP. JSON-RPC over stdio or WebSockets, as used by MCP and the Language Server Protocol, also returns errors inside successful-looking responses. A client for it could reuse forms and matching, and replace only the sending and the HTTP-specific parts: `method`, `url`, `encoding`, path, query, status and header fields, the default error forms, and `raw_response`, which would hold that transport's own response ([decision 17](decisions_log.md)).

The public interface stays HTTP-only. This is an internal boundary, not a promise of other transports.

## 13. Planned for later

**Generating contracts.** A later version could write contracts as source files, never as classes built at run time, which type checkers cannot see. Models themselves can come from an existing generator such as datamodel-code-generator; call-contract would add the method, URL, encoding and forms around them. There are three possible sources:

- **JSON Schema or OpenAPI.** The richest source: OpenAPI gives the method, path, request body and a response for each status code, so error forms with their own status codes can be generated too. Specs rarely describe errors returned inside a 200, so those are still written by hand.
- **A sample success response.** One response under-describes its shape: fields that happened to be absent are missed, a `null` gives no type, and an empty list gives no element type. A generator would also write `ok: bool` rather than `ok: Literal[True]`, the loose success form §7.2 warns about, so the fields that decide matching always need review.
- **An `UnexpectedResponse`.** It keeps the whole raw response, so a helper could turn one into a draft `ErrorForm`: call, see what came back unmatched, generate a draft, pin its deciding fields, and add it to the contract.

**Running this document's examples as tests.** Tests that check an example or rule from this document are marked `doc_example`, so `uv run pytest -m doc_example` runs them. The marker only labels a test, though: if an example here changes, its test does not notice. A later version could run the code blocks in this document directly, with a tool that tests the examples in markdown files, such as pydantic's `pytest-examples`. The examples would first need to run on their own, since many leave out imports or use `...` for code that is not shown.

## 14. Dependency changes to watch for

Four changes to Python or pydantic would change how contracts are written, or let the library drop a workaround. v0 does not wait for any of them.

| Change | Where it stands | What it changes here |
|---|---|---|
| **pydantic supports sentinels,** and lets one be written as `null` in JSON | Python 3.15 has `sentinel()`, but pydantic cannot build a schema for one (checked on pydantic 2.14.4). We are waiting on the result of [pydantic issue #14264](https://github.com/pydantic/pydantic/issues/14264), which asks for support (open, checked 2026-12-27). It leaves out JSON mode, which request bodies use, so we commented there with our need to write one as `null`. Without that part, the library would have to turn `NULL` into `null` itself | `NULL` becomes a sentinel and `Null` is removed. Contracts that use `Null` in an annotation change it to `NULL` (§5.4) |
| **Python supports inline `TypedDict`s,** and pydantic then supports them too | [PEP 764](https://peps.python.org/pep-0764/) is a draft, and is not in Python 3.15 (checked 2026-12-14) | Nothing in the library. A nested shape could be written where it is used, instead of at the top of the module (§6.8.5) |
| **pydantic treats `None` and `NoneType` as the same** in a generic model's brackets | They give separate classes, with or without this library. We reported this in [pydantic issue #14699](https://github.com/pydantic/pydantic/issues/14699). It is still open, but pydantic has deferred it as low impact, because it is looking into refactoring generics in v3 (checked 2026-12-27). So we expect to keep the workaround for as long as the library uses pydantic v2. To check a new version, see whether `Page[None] is Page[NoneType]` is true (it is false on pydantic 2.14.4, checked 2026-12-27) | The library no longer needs to change `NoneType` back to `None`. If pydantic does the same for nested types, the exception for a nested `None` goes too (§4.2). Contracts do not change |
| **pydantic gives the same class however a generic model is filled in** | Filling a model in two steps can give a different class from filling it in one. For a model with two parameters, `Pair[T, User][Issue]` and `Pair[Issue, User]` are separate classes (checked 2026-12-27 on pydantic 2.14.4). This is part of the same issue, [#14699](https://github.com/pydantic/pydantic/issues/14699), so it is deferred too | The library no longer needs to rebuild a generic form from all its arguments after filling it. Contracts do not change |

## 15. Open questions

- **Type parameters used only by fields.** A base can have a type parameter that no form slot uses, only a field: `class JsonRequestForm[B](RequestForm[Ok])` with `body: Annotated[B, Body()]`. Used without brackets, as `class Request(JsonRequestForm)`, `B` is left unfilled. pydantic then accepts any value for `body`, and pyright, mypy and ty type it as `Any` without reporting it (checked on pydantic 2.14.4, pyright 1.1.414, mypy 2.5.0 and ty 1.4.0). §1's rule covers forms, so reading a request's forms does not see this. Whether such a parameter must be filled too is to be decided when request fields are built.
- **Generic `TypedDict`s and dataclasses used without brackets inside a form.** With `class Edge[T](TypedDict)`, a form listed as `Page[Edge]` leaves `T` unfilled, and no error is raised. pydantic then accepts any value for the fields that use `T` (checked 2026-12-30 on pydantic 2.14.4), and pyright, mypy and ty type them as `Any` or `Unknown` without reporting it by default (checked on pyright 1.1.414, mypy 2.5.0 and ty 1.4.0). One whose parameters have defaults works, because pydantic uses them. A generic form in the same place, `Page[SearchResults]`, already raises an error (§4.2), and raising one here too is the likely answer. It is to be decided together with the aliases below.
- **Aliases used without brackets inside a form.** With `type IssueOr[E] = Issue | E`, a form listed as `SearchResults[IssueOr]`, or one with a field typed `items: list[IssueOr]`, leaves `E` unfilled. pydantic then accepts any value for the items (checked 2026-12-28 on pydantic 2.14.4). pyright, mypy and ty do not report it by default, though mypy does with `--strict` (checked on pyright 1.1.414, mypy 2.5.0 and ty 1.4.0). An alias whose parameter has a default works, because pydantic uses the default. Listed directly as a form, `RequestForm[Ok, WithShared]` already raises an error (§4), and raising one here too is the likely answer. It is to be decided when `Contract` checks each form's fields (§10.1), since reading a request's forms does not look at fields.
- **Markers hidden by a `type` alias.** A field can be typed with an alias that holds a marker: `type Owner = Annotated[str, Path()]` and then `owner: Owner`. pydantic does not list the `Path()` in the field's metadata, as it does when the marker is written on the field itself (checked 2026-12-27 on pydantic 2.14.4). The library would then see no marker and could send the field in the body instead of the URL. Whether to look inside the alias, or to reject a field whose alias holds a marker, is to be decided when `Contract` checks the markers (§10.1). It affects every marker: `Path()`, `Query()`, `Header()`, `Body()`, `Status()` and `AnyItem()`.
