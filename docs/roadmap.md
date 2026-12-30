# call-contract implementation roadmap

**Status:** step 2 in progress. **Last updated:** 2026-12-30.

The order to build v0 in, and roughly how each part works. [design.md](design.md) is the source of truth for the detail, and every § number here refers to it. Edge cases are left out on purpose: they are worked through when each step is built.

## 1. Approach

**Build one simple call end to end first, then widen it.** The riskiest part of the library is the chain from a request class to its contract, its forms and a typed result. Step 2 proves that chain with the smallest contract that works. Each later step adds features to something that already runs.

| Step | Builds | Main modules | Done when |
|---|---|---|---|
| 1 | Project setup | None | The tools run on an empty package |
| 2 | One simple call, end to end | `forms/`, `contract.py`, `matching.py`, `client.py`, `exceptions.py` | A JSON call returns a typed success or error form |
| 3 | Everything a request can send | `markers.py`, `null.py`, `client.py` | Every request example in §5 sends what it should |
| 4 | Everything a response can match | `markers.py`, `matching.py` | Every response example in §6 matches the right form |
| 5 | Default error forms and unexpected responses | `default_errors.py`, `exceptions.py` | Every response ends in a form or a clear exception |
| 6 | Definition checks | `contract.py` | Every broken contract in §10.1 fails at import |
| 7 | Type checking | None | Every public type works in pyright, mypy and ty |
| 8 | Release preparation | All | The examples in the docs run, and v0 can be published |

Every step includes its own unit tests. The full type tests wait for step 7, once the public types have settled. The return types of `call` and `try_call` are the exception: they are checked in step 2 and again in step 5, because a problem there would change the design.

## 2. Steps

### Step 1: Project setup

- **Replace the template.** Remove the placeholder function, its test and the command-line script entry, then create the modules listed in §12 as they are needed.
- **Add the dependencies.** pydantic and httpx2 are needed at run time. pyright and mypy join ty as development tools, because the public types are tested against all three.
- **Add `py.typed`,** so that type checkers read the library's own types.

### Step 2: One simple call, end to end

The target is a contract with a JSON body, one success form and one error form, called against httpx2's `MockTransport`.

- **Forms (§4, §6.4).** `RequestForm`, `SuccessForm` and `ErrorForm` are pydantic base classes. `RequestForm` is generic over the success and error forms, and sets the request defaults: unknown fields rejected, read-only, and rejected values hidden in errors. Response forms carry `raw_response` as a plain attribute that pydantic does not know about.
- **Reading the list of forms (§4.2, §11).** The library reads the forms back from what pydantic records about `RequestForm[...]`, and flattens unions into an ordered list. It must also follow an API's own request base, such as `GitHubRequestForm`, through every layer of bases, where pydantic does not fill in the parameters. **This is the biggest technical risk, so build it first.**
- **Linking a request to its contract (§4).** When a contract class is defined, `Contract` records itself on its `Request` class. That link is how the client finds the method and URL from the request alone. This step also covers `base=True`, and the library's own copy of an inherited `Request`.
- **Matching (§7.2, §12.1).** Matching takes the status, headers and body bytes, tries each form in order and returns the first that validates. It never imports httpx2. At this stage it handles JSON objects and the rule that a success needs a 2xx status.
- **Client (§9).** `Client` finds the contract, builds the request, sends it, passes the response to matching and attaches `raw_response`. `call` and `try_call` share all of this, and differ only in whether an error form is raised or returned.
- **Exceptions (§10).** Add `ContractError`, `CallFailed` and `UnexpectedResponse`. Until step 5, the message of `UnexpectedResponse` gives only the status, so it cannot leak anything.
- **Type tests (§11).** Check that pyright, mypy and ty all infer the right result for `call` and `try_call`. If they do not, the design needs to change, so it is best to know now.

### Step 3: Requests

- **Markers (§5.1, §5.2).** `Path()`, `Query()`, `Header()` and `Body()` are small objects placed inside `Annotated`. The client reads them to sort a request's fields into URL, query string, headers and body. One shared helper works out each field's outgoing name from its marker, alias or field name, and step 4 reuses it.
- **URL building (§4.1, §5.1).** Path values are encoded and put into the placeholders. Query fields are added after any query string already in the contract's `url`. httpx2 joins a relative `url` to its `base_url`.
- **Body encoding (§5.3, §6.7).** The body is sent as JSON or as a form, depending on `encoding`. Aliases are applied at every depth, and a `Body()` field is sent as the whole body.
- **Leaving out and sending null (§5.4).** Fields left as `None` are dropped. `NULL` is a special value that survives that step and is written as `null`.
- **Secrets (§5.3, §8.1).** Secret fields are unwrapped only when the request is built, so the API gets the real value while printed forms stay masked.

### Step 4: Responses

- **Status and header fields (§6.1).** `Status()` is added, and `Header()` now reads as well as sends. Matching builds one input for each form: marked fields come from the status or headers, and the rest from the body. pydantic then validates everything together. A success form with a status field uses it in place of the 2xx rule.
- **Reading any body (§7.1).** The body is sorted once into empty, JSON or not JSON. An empty body counts as an empty object. A body that is not JSON can match only forms with no body fields.
- **Whole-body fields (§6.7).** A `Body()` field receives the whole body, for APIs that answer with an array or a bare value.
- **`AnyItem` (§6.8.2).** This marker checks that at least one item in a list matches a given shape, before pydantic validates the list. All other nesting is plain pydantic, so it needs tests rather than code.

### Step 5: Default error forms and unexpected responses

- **Default error forms (§6.2).** `StatusError` and one small subclass for each common status code. The client tries them after the contract's own forms, unless the contract turns them off. `StatusError` also joins the return type of `try_call`, so the type tests are updated.
- **The `retryable` label (§6.3).** A class attribute on error forms that defaults to `False`. The library never acts on it.
- **Recording why nothing matched (§10.3.2).** Matching keeps the validation error of each form it tried, and `UnexpectedResponse` exposes them as `mismatches`.
- **Returning unexpected responses (§9).** `try_call` gains `allow_unexpected`, with the two type declarations described in §11.
- **The exception messages (§10.3).** `CallFailed` shows the form that matched. `UnexpectedResponse` shows the method, the contract's URL with secrets masked, the status and the names of the fields that failed. `response_in_message` adds the full response. **Test this with realistic secrets,** because these messages end up in logs.

### Step 6: Definition checks

- **`Contract` runs a list of small checks when a class is defined (§10.1).** Each check looks for one mistake and raises a `ContractError` that names the contract, the problem and the fix.
- **They come after the features they check.** Most depend on markers, encodings and forms that exist only after steps 3 to 5.
- **Start with the mistakes people will make most:** a missing setting, a class that is not a form, and URL placeholders that do not match the path fields. Then add the rest of §10.1.
- **Two alias checks look inside a form's brackets (§4).** One finds an alias that uses a type parameter it does not declare, because the form could then accept anything. The other finds an alias that has type parameters and names itself, which now ends in Python's `RecursionError`. The second has to come before the forms are read, because reading them is what recurses.

### Step 7: Type checking

- **Check every public type in pyright, mypy and ty (§11).** Steps 2 and 5 check only the return types of `call` and `try_call` on simple contracts. This step covers the rest: every way of listing forms (§4), such as unions, type aliases, request bases and generic forms, and the markers and settings used to write a contract.
- **Use `assert_type` to confirm what each checker infers.** Running the code cannot show this, because Python ignores type hints at run time.
- **Check what design.md says about type checkers.** It records several cases that a checker accepts or rejects, each checked by hand on one version. Turn these into tests, so that a change in a later version is noticed.

### Step 8: Release preparation

- **Run the documentation's examples.** Turn the main examples in design.md into tests, so that the docs and the code agree.
- **Try it on real APIs.** Write contracts for a few, such as Slack and a GraphQL API, to find anything awkward before others depend on it.
- **Lower the Python version (§12).** Once everything works on 3.15, lower the floor as far as it will go.
- **Write the README** and fill in the package description.

## 3. After v0

These are out of scope for v0 (§2, §13), and nothing in the steps above should wait for them: async calls, file uploads, streaming, receiving requests, shorter markers and generating contracts. Keeping matching free of httpx2 from step 2 is what keeps async a small addition.

**Investigate tools that find gaps in the tests.** Nothing is decided yet. Coverage shows that a line ran, not that a test would notice it going wrong, and these tools check more than that. There are two kinds:

- **Property-based testing: Hypothesis.** You state a rule that should always hold, and it generates inputs that try to break it. Matching (step 2) is the likeliest place for it, with a rule such as "any response body gives a form or a documented error".
- **Mutation testing.** It makes small mistakes in the code, one at a time, and lists the ones that no test catches. `forms/read.py` is a good file to try first. Check that the tool can read `type X = ...` and `class A[T]`, and how long it takes on Windows.

| Mutation testing tool | What we know so far (looked up 2026-12-29) |
|---|---|
| mutmut | The simplest to start with, and actively maintained. Lists Python 3.15 as supported. Slower on Windows, where it starts a new process for every mistake |
| cosmic-ray | Actively maintained. Takes more setting up, but can share the work between machines |
| pytest-gremlins | Newer. A pytest plugin |
| fest, fermut | Newer, and written in Rust. Their makers say they are faster, but we have not checked |
| mutatest, MutPy | Largely unmaintained, so not recommended |
