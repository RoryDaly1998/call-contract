# Test review history

[history.json](history.json) records when each test class was last reviewed, so it is easy to see which ones have changed since and may need a new review. A review here means a run of the `python-test-reviewer` agent, which checks one test class at a time.

Claude keeps the file up to date, not the review agent. An entry needs the commit made after the review, which does not exist yet when the agent finishes.

## 1. What an entry holds

There is one entry for each test class, named by its file and class, as pytest names it:

```json
"tests/unit/call_contract/forms/test_read.py::TestUnpackUnion": {
  "last_review": {"date": "2026-12-30", "commit": "bda0e91"},
  "skips": ["2027-01-04"]
}
```

| Field | What it holds |
|---|---|
| `last_review.date` | The date of the last review |
| `last_review.commit` | The first commit made after that review, which holds the class as it was reviewed. `null` until that commit is made |
| `skips` | The date of each time the class had changed but was not reviewed, since the last review. `[]` if there are none |

`last_review` is `null` for a class that has never been reviewed.

## 2. Rules

- **A review replaces the last one.** Set `last_review.date` to the date of the review, set `last_review.commit` to `null` and empty `skips`. Do this as soon as the review finishes, only for the classes it covered in full.
- **Fill in the commit once the user has made it.** It is always the commit that holds the review's changes, so the entry itself goes into a later commit. If the review changed nothing, use the latest commit at the time of the review.
- **A skip adds its date and nothing else.** When the user chooses which classes to review, add the date to `skips` for every class that was discussed with the user and was deliberately left out. Do not skip classes that were not discussed. Leave `last_review` as it is. A class that has not changed gets no skip.
- **A skipped class counts as dealt with until it changes again.** Don't suggest it for review because of changes made before its latest skip.
- **Always compare with the last review, not the last skip.** Several small changes, each skipped, can add up to a lot that nobody has reviewed. When a skipped class changes again, count everything since `last_review.commit`.
- **Keep one entry for every test class.** Add a new class with `last_review` as `null` and `skips` as `[]`. When a class is renamed or moved, rename its entry. When one is deleted, delete its entry.

## 3. Finding what needs a review

- **Compare each class with its last review.** `git diff <commit> -- <test file>` shows what has changed in its file since then.
- **Look at the code and helpers too.** A class can need a review when its own lines have not changed, because the code it tests or the helpers it uses have.
- **Judge the size of the change.** New classes, many new cases and changes to what is mocked are worth a review. Renames and changes to layout alone are not. Claude recommends which classes to review, and the user decides.
