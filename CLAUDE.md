# call-contract

**Status:** design, before any code. **Last updated:** 2026-12-15.

call-contract is a Python library that describes an external API call as one class, its contract: the request it sends, the success response it expects, and every error the API can return, including errors inside a 200 response.

## 1. Where things are

- **The design is in [docs/architecture.md](docs/architecture.md), and the reasons for it are in [docs/decisions_log.md](docs/decisions_log.md).** Read the sections that apply before building or changing anything. The design doc is the source of truth.
- **The code is still the uv template.** `src/call_contract/__init__.py` and `tests/test_main.py` are placeholders. The planned module layout is in architecture.md §12.

## 2. Rules

- **Don't change the design on your own.** Raise it with the user first. An agreed change updates both docs together, following the `documentation-writing` skill.
- **Use httpx2, not httpx.** httpx2 is Pydantic's continuation of httpx, with a new import name. The only runtime dependencies are pydantic v2 and httpx2.
- **Write for Python 3.15.** The supported floor is lowered later, so don't lower it while building.
- **Public types must work in pyright, mypy and ty.** The project itself is checked with ty, but users run all three.
- **Follow the project's skills:** `python-coding-standards` for code, `python-test-writing-and-refactoring` for tests and `documentation-writing` for docs.
- **Run tools through uv,** such as `uv run pytest` and `uv run ty check`.
- **Don't read `.env` files.** A hook blocks them, because they can hold secrets.
