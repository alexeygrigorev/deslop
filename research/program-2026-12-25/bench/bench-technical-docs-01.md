Genre: technical-docs
Topic: Git branching strategy
Prompt: Write technical documentation explaining Git branching for a development team.

Git branching allows developers to work on features, fixes, and experiments in isolation without affecting the main codebase. A branch is essentially a lightweight, movable pointer to a specific commit, which makes creating and switching between branches fast and inexpensive.

To create a new branch, use the command `git branch feature-login`. To switch to it, run `git checkout feature-login`, or combine both steps with `git checkout -b feature-login`. Once on the branch, commits are recorded independently of other branches, allowing parallel lines of development to proceed simultaneously.

When the work on a branch is complete, it can be merged back into the main branch using `git merge`. If the same lines of code were modified on both branches, a merge conflict may occur. In that case, Git marks the conflicting sections, and the developer must resolve them manually before completing the merge.

Many teams adopt a structured branching strategy, such as Git Flow or trunk-based development, to coordinate work across multiple developers. A clear strategy typically defines which branches are long-lived, how releases are prepared, and how hotfixes are handled. Following consistent naming conventions and deleting branches after they are merged helps keep the repository clean, organized, and easy to navigate for the entire team.
