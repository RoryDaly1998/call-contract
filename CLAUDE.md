# call-contract

**Status:** building v0. **Last updated:** 2026-12-31.

call-contract is a Python library that describes an external API call as one class, its contract: the request it sends, the success response it expects, and every error the API can return, including errors inside a 200 response.

## 1. Where things are

- **The design is in [docs/design.md](docs/design.md), and the reasons for it are in [docs/decisions_log.md](docs/decisions_log.md).** Read the sections that apply before building or changing anything. The design doc is the source of truth.
- **The code is built in the order set by [docs/roadmap.md](docs/roadmap.md).** The module layout is in design.md §12. `tests/unit/` and `tests/integration/` each mirror it.
- **Unit tests mock every collaborator, and integration tests run the real code together.** `uv run pytest tests/unit` runs the unit tests alone, `uv run pytest tests/integration` runs the integration tests alone and `uv run pytest` runs both.
- **Tests that check an example or rule from design.md are also marked `doc_example`,** so `uv run pytest -m doc_example` runs them. If only some cases of a parametrised test come from design.md, mark those cases with `pytest.param(..., marks=pytest.mark.doc_example)` and not the whole test. When a design.md example changes, update its tests too.

## 2. Rules

- **Don't change the design on your own.** Raise it with the user first. An agreed change updates both docs together, following the `documentation-writing` skill.
- **Use httpx2, not httpx.** httpx2 is Pydantic's continuation of httpx, with a new import name. The only runtime dependencies are pydantic v2 and httpx2.
- **Write for Python 3.15.** The supported floor is lowered later, so don't lower it while building.
- **Check the library's own code with ty only.** Don't change code in `src/` to satisfy pyright or mypy, because neither reports errors inside an installed library.
- **Code that users write must pass pyright, mypy and ty.** This covers contracts, requests, forms and the results of calls. After changing a class or function that users subclass or call, check an example contract with all three. ty alone can miss a problem: with `frozen=True` on `RequestForm`'s class line it reported nothing, but pyright and mypy rejected every ordinary request.
- **Follow these skills:** `python-coding-standards` for code, `python-test-writing-and-refactoring` for tests and `documentation-writing` for docs.
- **Keep [tests/review_history/history.json](tests/review_history/history.json) up to date.** It records when each test class was last reviewed. Update it yourself, following [review_doc.md](tests/review_history/review_doc.md), when a test review finishes, when its changes are committed, when the user skips a changed class, and when a test class is added, renamed or deleted.
- **Run tools through uv,** such as `uv run pytest` and `uv run ty check`.
- **Don't read `.env` files.** A hook blocks them, because they can hold secrets.
