Model: mira (Muse Wonder)
Genre: technical-docs
Topic: Git branching strategies
Prompt: Write technical documentation about Git branching strategies

# Git Branching Strategies

A branching strategy is a set of conventions a team follows when creating, naming, and merging branches in Git. Choosing a strategy that matches your release process helps keep the codebase stable, makes collaboration predictable, and reduces painful merge conflicts. This document describes the three most widely used approaches.

## Git Flow

Git Flow is a structured model built around two permanent branches: `main`, which always reflects production, and `develop`, where completed work is integrated. Supporting branches include:

- **Feature branches**, created from `develop` and merged back when the feature is complete
- **Release branches**, used to prepare and stabilize a new version
- **Hotfix branches**, created from `main` to fix urgent production issues

Git Flow suits projects with scheduled releases and multiple supported versions, but its complexity can slow down teams that deploy continuously.

## GitHub Flow

GitHub Flow is a lightweight alternative. There is a single permanent branch, `main`, which must always be deployable. Developers create short-lived feature branches, open a pull request for review, and merge once the changes are approved and the automated tests pass. Deployment typically happens immediately after merging. This model works well for web applications and teams practicing continuous delivery.

## Trunk-Based Development

In trunk-based development, all developers commit to a single branch, the trunk, either directly or through branches that live for no more than a day or two. Incomplete features are hidden behind **feature flags** rather than long-lived branches. This approach minimizes merge conflicts and supports very high deployment frequency, but it requires disciplined testing and reliable automation.

## Choosing a strategy

Consider your release cadence, team size, and regulatory requirements. Whatever you choose, document the conventions, apply them consistently, and revisit them as your team evolves.
