# Today's `@a11ign/foresay` imports continue as a facade on the earlier version line

Core must ask for no Playwright, and projects that import `withAnnouncements` from `@a11ign/foresay` must keep working without a change. That export is synchronous, so a core without dependencies cannot provide it. We decided that the earlier version line of `@a11ign/foresay` becomes a facade that re-exports `@a11ign/foresay-playwright`, which depends on the later line of `@a11ign/foresay`.

## Considered Options

- **Core loads the add-on on demand.** An undeclared dependency, with no types, that breaks old users until they install a second package.
- **Core depends on the add-on.** A circle, and Playwright would be back in core's tree.
- **Break the old imports with a migration note.** The ticket asks for a tested transition that keeps them.

## Consequences

- The facade gives every name, subpath and command the package has just before the move, `./core` and `foresay open` included. It reaches core through a subpath of the add-on, because it cannot depend on its own name.
- An old project has two versions of one package name installed, one beneath the other. A trial with stub packages on 1 January 2027 installed and ran this way with npm and with pnpm 10.34.5.
- With pnpm, such a project cannot import `@a11ign/foresay-playwright` itself. So what the facade writes into a project, such as the wrapper config of `foresay test`, names `@a11ign/foresay`.
- The facade's version must be lower than core's and outside the range the add-on accepts. The release decides the numbers.
- Rollback: before a release, revert the move. After one, a project stays on the earlier line.
