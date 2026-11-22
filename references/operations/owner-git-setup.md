# Owner Git setup

Provide this advisory when handing a completed new skill to its owner for repository initialization and first publication. The owner runs the Git commands; skill authoring and deployment do not execute this sequence.

Run inside the skill's own root directory, with Git identity configured, no existing local Git metadata, and an existing empty remote repository controlled by the owner. Replace `URL` with that repository's actual clone URL. Review the package contents and intended ignore rules before staging.

Run one command at a time and continue only after success. Pause at the remote checks to confirm the intended repository and absence of advertised refs before pushing.

```powershell
git init -b main
git add -A
git commit -m "initial commit"
git remote add origin "URL"
git remote -v
git ls-remote origin
git push --set-upstream origin main
git branch -vv
```

`git remote -v` should show the intended fetch and push URLs. For the empty-remote workflow, `git ls-remote origin` should finish successfully with no advertised refs. Check `$LASTEXITCODE` immediately; it should be `0`. Blank output after a failed connection does not establish an empty repository. If refs are returned, inspect the existing history before proceeding. See [remote reference inspection](https://git-scm.com/docs/git-ls-remote).

After a successful push, `git branch -vv` should show the current branch as `main` with `[origin/main]`. `--set-upstream` records that tracking relationship, allowing later owner-run pushes to use `git push`. See [push tracking](https://git-scm.com/docs/git-push) and [branch inspection](https://git-scm.com/docs/git-branch).

## Existing repositories

Reuse the repository's existing history and remote configuration instead of repeating the initialization sequence. `git init -b main` selects the initial branch for a newly created repository; it does not rename an existing branch during reinitialization. When the owner intends to rename the current branch to `main`, use `git branch -m main` after checking existing branch names. Preserve an existing `origin` rather than repeating `git remote add origin`. See [repository initialization](https://git-scm.com/docs/git-init).
