# call-contract architecture

**Status:** design, before any code. **Last updated:** 2026-12-14.

## 1. Purpose

call-contract describes an external API call as one class, its **contract**: the request it sends, the success response it expects, and every error form the API can return, including errors that arrive inside a 200 response.

A client checks the request against the contract, sends it through an httpx client you provide, checks the reply against the contract, and gives back either the typed success or the typed error form that matched. You choose whether errors are raised or returned.

It adds no speed and no new kind of validation: pydantic does the validating. Its job is to make an API's contract readable in one place, so that the code calling it never has to dig through a raw reply to find out whether the call worked.

### The problem it solves

Many APIs report failure in the body of a successful response:

- Slack answers `200 {"ok": false, "error": "channel_not_found"}`.
- GraphQL APIs answer `200 {"data": null, "errors": [...]}`.

HTTP clients see a 200 and treat it as success, so each caller re-checks the body by hand. Describing both forms takes several pydantic models, a union, and code that picks between them, spread over several places. call-contract puts all of it in one class and does the picking.

## 2. Scope

**In v0:**

- Outgoing calls: your code calls someone else's API.
- Synchronous calls through an `httpx.Client`.
- JSON and form-encoded request bodies.
- Matching a reply by status code, headers and body content.

**Not in v0:**

- **Receiving requests.** A contract describes a call from both sides, so a receiver can be added later without changing contracts (decision 1), but v0 only sends.
- **Async.** An `httpx.AsyncClient` version would double the public interface.
- **Paging, retries and logging.** They differ for every API and every place the code runs, so they stay in your code. httpx already provides default headers and `event_hooks` for logging.
- **Credentials.** See §6.

**Never:** generating clients or contracts from OpenAPI, speed optimisation, and validation beyond what pydantic does.

## 3. Terms

| Term | Meaning |
|---|---|
| **Contract** | A class describing one call: its method, URL and encoding, with the request model, success form and error forms inside it |
| **Request model** | The pydantic model of what is sent: the body, and optionally the headers. It names the call's success form and error forms |
| **Success form** | The pydantic model of a reply that means the call worked |
| **Error form** | A pydantic model of a reply that means the call failed, with an optional condition saying when it applies |
| **Condition** | A rule on the reply's status code, headers or body fields that must hold before an error form is tried |
| **Client** | The object that runs a contract: check, send, match, return or raise |
| **Unexpected reply** | A reply that matches neither the success form nor any error form |

## 4. Contracts

A contract is a subclass of `Contract`. Everything about the call sits inside it:

```python
from typing import Literal
from pydantic import BaseModel
from call_contract import Contract, ErrorForm, RequestFor, body

class FilesInfo(Contract):
    method = "POST"
    url = "https://slack.com/api/files.info"
    encoding = "form"

    class Ok(BaseModel):
        ok: Literal[True]
        file: SlackFile

    class FileNotFound(ErrorForm, when=body(ok=False, error="file_not_found")):
        ok: Literal[False]
        error: Literal["file_not_found"]

    class Request(RequestFor[Ok, FileNotFound | SlackError]):
        file: str
```

```python
info = client.call(FilesInfo.Request(file=file_id))    # typed as FilesInfo.Ok
```

- **`Request` names the results.** The request model subclasses `RequestFor[success form, error forms]`. That is how a type checker knows what a call returns (§8), and how the client finds the forms at run time. Python evaluates a class's bases when the class is defined, so the success form and error forms must be defined above `Request` inside the contract, or outside it.
- **Error forms subclass `ErrorForm`** and may give a condition with `when=`.
- **The contract holds no logic.** It only describes the call. When the class is defined, `Contract` checks it: that `method`, `url` and a `Request` exist, that `Request` subclasses `RequestFor`, and that each error form subclasses `ErrorForm`. It also links `Request` back to its contract, so the client can find the method and URL from a request alone. A broken contract fails at import, not on its first call.
- **Shared error forms are defined once, outside any contract.** An API's common errors, such as Slack's general failure, are listed in each contract that can return them:

```python
class SlackError(ErrorForm, when=body(ok=False)):
    ok: Literal[False]
    error: str
```

- **Specific forms don't narrow shared ones by inheritance.** `FileNotFound` repeats `ok` and `error` instead of subclassing `SlackError` and narrowing `error: str` to a literal. pyright and ty reject narrowing an inherited field's type, because pydantic fields can be reassigned. A base class can still share fields that subclasses leave unchanged.
- **Shared settings go on a base contract.** Settings common to an API's contracts, such as the encoding, go on an intermediate class: `class SlackContract(Contract): encoding = "form"`.

### Models from elsewhere

The request model and success form are ordinary pydantic models, and call-contract does not care where they come from (decision 3). Models generated from JSON Schema or OpenAPI are used by name. A generated request model becomes the contract's request by inheriting from both:

```python
class FilesInfo(Contract):
    method = "POST"
    url = "https://slack.com/api/files.info"

    class Request(FileInfoToSlack, RequestFor[FileInfoSuccess, SlackError]):
        pass
```

Refer to external models by their own names rather than aliasing them inside the contract (`Ok = FileInfoSuccess`): mypy does not accept a class attribute as a type.

### Request headers

A contract can describe the headers a request must carry, such as "an `Authorization` header in the form `Bearer xoxb-…`", with an optional `headers` model:

```python
class SlackHeaders(BaseModel):
    authorization: Annotated[str, Field(pattern=r"^Bearer xox[bp]-")]

class FilesInfo(Contract):
    headers = SlackHeaders
    ...
```

httpx gives header names in lowercase, so the headers model uses lowercase names. A name with a hyphen needs an alias: `Field(alias="retry-after")`.

The contract describes only the header's **shape**. Its **value**, the actual token, comes from your httpx client at run time (§6).

### Encoding

`encoding` is `"json"` (the default) or `"form"`.

- **JSON:** the request model is serialised with `model_dump(mode="json", exclude_none=True)` and sent as the body.
- **Form:** each field becomes a form field. Fields that are not plain values (objects and lists) are sent as JSON strings, which is how Slack expects fields like a modal's `view`.

## 5. Matching a reply

### Reading the body

Before matching, the client reads the body once:

- **Empty** (a 204, or any reply with no content): the body is `None`. A success form for such a call is `None` itself: `RequestFor[None, ...]`.
- **JSON:** parsed into plain data.
- **Anything else** (an HTML error page from a proxy, plain text): the body cannot be validated. Only error forms whose conditions use the status or headers alone, and whose model has no body fields, can match. Otherwise the reply is unexpected.

### Order

The client then decides what the reply is in a fixed order. The first rule that matches wins.

1. **Success first.** If the status is 2xx and the body validates against the success form, the reply is a success. A loose success form can swallow errors: if `FilesInfo.Ok` did not pin `ok: Literal[True]`, an `ok: false` body could validate as a success. Describing the success form precisely is the contract author's job.
2. **Error forms, in the order `RequestFor` lists them.** An error form matches when its condition holds (if it has one) **and** the body validates against its model. List specific forms before general ones: `FileNotFound | SlackError`, not the reverse, or `SlackError` would match first.
3. **Otherwise, unexpected.** The reply becomes an `UnexpectedReply`, which carries the status, headers and raw body so you can see what arrived.

### Conditions

| Condition | Holds when |
|---|---|
| `status(404)`, `status("4XX")` | The status code equals the given code, or falls in the given class |
| `header("retry-after")`, `header("content-type", "text/html")` | The header is present, or present with that value (names are case-insensitive) |
| `body(ok=False, error="file_not_found")` | Each named top-level body field equals the given value |

A condition can combine several checks (`when=status(429) & header("retry-after")`), and all of them must hold.

Conditions are optional. Without one, an error form matches whenever the body validates against its model. A GraphQL error form whose model requires a non-empty `errors` list needs no condition, for example. Conditions are for forms that validation alone cannot tell apart, or for cheap checks such as a status code.

## 6. Credentials

call-contract holds no credentials and knows no authentication schemes. Every API proves identity differently: bearer tokens, API keys in headers or query strings, short-lived JWTs, signed requests, OAuth tokens that expire. Supporting them all would never end, and it would put secrets into contract classes, which are static definitions you might share or publish.

- **The shape of authentication belongs in the contract:** the `headers` model can require an `Authorization` header and check its format.
- **The value belongs in your httpx client:** set it as a default header (`httpx.Client(headers={"Authorization": f"Bearer {token}"})`), or with httpx's own `auth=` support for anything that must be computed per request.

The header check (§7, step 2) runs against the request as built, which includes the client's default headers. Headers that httpx adds later, from an `auth=` flow or an event hook, are not part of that check.

## 7. Calling

```python
from call_contract import Client, CallFailed

client = Client(http=httpx.Client(headers={"Authorization": f"Bearer {token}"}, timeout=5))

# Raise on an error form
try:
    info = client.call(FilesInfo.Request(file=file_id))       # typed as FilesInfo.Ok
except CallFailed as failed:
    match failed.error:                                       # an error form or UnexpectedReply
        case FilesInfo.FileNotFound(): ...
        case _: raise

# Or return it
result = client.try_call(FilesInfo.Request(file=file_id))
# typed as FilesInfo.Ok | FilesInfo.FileNotFound | SlackError | UnexpectedReply
match result:
    case FilesInfo.Ok(): ...
    case FilesInfo.FileNotFound(): ...
```

Both methods take the same steps:

1. **Find the contract.** The request's class leads to its contract, and so to the method, URL, encoding and forms. pydantic has already validated the request when it was built.
2. **Build it and check the headers.** The client builds the HTTP request with `http.build_request`, which merges in the httpx client's default headers. It then validates the headers against the contract's `headers` model, if there is one. A request that fails here is a bug in the calling code, so the client raises `InvalidRequest` and sends nothing.
3. **Send** it through the httpx client.
4. **Match** the reply (§5).
5. **Return or raise.** `call` returns the success and raises `CallFailed` (holding the error form or `UnexpectedReply`) for anything else. `try_call` returns whichever one matched.

Transport failures, such as timeouts and connection errors, are httpx's own exceptions, and they propagate unchanged. call-contract never wraps them and never retries.

## 8. Typing

`RequestFor`'s type parameters let type checkers follow a call:

- `client.call(FilesInfo.Request(...))` is typed as returning `FilesInfo.Ok`;
- `client.try_call(FilesInfo.Request(...))` is typed as returning `FilesInfo.Ok | FilesInfo.FileNotFound | SlackError | UnexpectedReply`.

The parameters sit on the request rather than on the contract because a type checker cannot see a nested class through a class passed as an argument: `client.call(FilesInfo, request)` could not be given a return type, but a request that names its own results can. At run time, the client reads the same parameters from pydantic's generic metadata on the `RequestFor[...]` base, so each form is named only once.

Exceptions cannot carry a static type in an `except` clause, so `CallFailed.error` is typed as any error form. Code that needs the checker to make it handle every error form should use `try_call`.

The library is checked under pyright, mypy and ty, with `assert_type` tests for the return types above. A prototype of this design passed all three (2026-12-14, pydantic 2.14).

## 9. Dependencies and layout

Runtime dependencies are **pydantic v2** and **httpx**, and nothing else.

```
src/call_contract/
  __init__.py      # public exports only
  contract.py      # Contract and RequestFor: definition checks, linking a request to its contract
  forms.py         # ErrorForm, UnexpectedReply
  conditions.py    # status, header, body, and combining them
  client.py        # Client: build, check, send, match, return or raise
  errors.py        # CallFailed, InvalidRequest
tests/             # mirrors src/; unit tests with httpx.MockTransport
```

## 10. Open questions

- **Path and query parameters.** How a contract places request fields in the URL path (`/user/repository_invitations/{id}`) or the query string, rather than the body.
- **Retryable labels.** Whether an error form can be marked retryable (for example `RateLimited`), so that callers' retry code can ask the error instead of hard-coding which forms to retry.
- **Supported Python versions.** `pyproject.toml` requires 3.15. The design needs only 3.12 (generic class syntax), and a lower floor would reach more users.

## 11. Decisions

Numbers never change; a new decision takes the next one.

| # | Decision | Alternatives considered | Rationale |
|---|---|---|---|
| 1 | One contract class per call, holding no direction; the code using it (a client now, a receiver later) decides the direction | An `outgoing=True/False` flag; separate request and response classes per direction | A flag would change what half the class means (errors "recognised" or "sent"), and type checkers cannot follow it. The contract is the same agreement from either side, and one contract can drive both sides of a test |
| 2 | v0 covers outgoing calls only | A receiver too | The unmet need is outgoing: errors inside a 200 reply. Receiving requests overlaps with web frameworks |
| 3 | Request and response models are plain pydantic models from any source | The library defines its own schema language | Users can keep their models where they are, including models generated from JSON Schema |
| 4 | The success form is tried first, against 2xx replies only | Errors first; success tried against every status | Keeps the rules simple: describing the success precisely is the author's job. A non-2xx reply that fits the success form is almost always an error page that happens to validate |
| 5 | Error forms are tried in the order listed; the first match wins; otherwise `UnexpectedReply` | Most-specific match; failing on ambiguity | Predictable and easy to read. An unmatched reply is kept whole so the author can extend the contract |
| 6 | The caller chooses: `call` raises, `try_call` returns | Raise only; return only | Raising is shorter at call sites; returning lets the type checker make the caller handle every form |
| 7 | No credentials and no authentication schemes; the contract checks header shape, and the httpx client supplies values | Built-in auth helpers | Every API authenticates differently, and secrets do not belong in static contract classes |
| 8 | No hooks, paging, retries or logging in v0 | Library hooks around sending and receiving | httpx already provides default headers, `auth=` and `event_hooks`, so v0 stays as small as possible |
| 9 | Everything about a call is nested in its contract, and the request names its results with `RequestFor[success, errors]` | Top-level models named in the contract's own type parameters, `Contract[Request, Success, Errors]`, called as `client.call(FilesInfo, request)` | Keeps the whole call in one class, which is the library's purpose, and still types each call's result. Putting the parameters on the contract would need every model at top level |
| 10 | Transport errors propagate unchanged | Wrap them in a library exception | The caller already knows httpx's exceptions, and wrapping hides detail |
