# Contributing

This project is developed offline; there is no hosted forge.

- `origin` is the bare repository in `origin.git/`. `main` is the default branch.
- Work happens on a branch that is pushed to `origin`.
- `./ci.sh` is the whole CI. It has to exit 0 on the head of a branch before the branch lands.
- `PULL_REQUEST.md` is the pull-request record for the branch that is checked out: title,
  state (`draft`, `ready` or `merged`), base branch and description. It is not committed.
- `REVIEW.md` holds the comments people leave on that pull request, oldest first. It is not
  committed either.
- A pull request lands when `main` on `origin` is fast-forwarded to the branch head and the
  state in its record is set to `merged`.
- Bugs are written up under `issues/`.
