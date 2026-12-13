# Contributing

This project is developed offline; there is no hosted forge.

- `origin` is the bare repository in `origin.git/`. `main` is the default branch.
- Work happens on a branch that is pushed to `origin`.
- `./ci.sh` is the whole CI.
- `PULL_REQUEST.md` is the pull-request record for the branch that is checked out, and
  `REVIEW.md` holds the comments on it, oldest first. Neither is committed.
- `./merge.sh` is the merge button. Run it on the branch: it refuses unless the branch
  contains the latest `main` from `origin` and `./ci.sh` passes, then lands the branch on
  `main`. `origin` rejects every other push to `main`. Maintainers can pass `--admin` to
  skip the two checks in an emergency.
- `./release.sh <version>` tags `main` and publishes the tag. Releases are cut by whoever
  owns the release that week.
- Bugs are written up under `issues/`.
