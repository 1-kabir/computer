# Issue: `$t` is typed `unknown` across the frontend

> Design record. `1-kabir/computer` has GitHub Issues disabled, so fork issues
> are recorded here in-repo. Status: **OPEN**
> Branch: `vibe/i18n-store-typing-cf69e1`

- **Filed:** 2026-12-06
- **Severity:** low (type safety) — no runtime breakage, but it hides real errors

## Problem

`svelte-check` reports 1539 errors, of which 1506 come from one cause: the `t`
store exported by `src/lib/i18n` is `Readable<unknown>`, so every `$t('key')`
call in the app evaluates to `unknown` — 1490 direct `$t` errors plus 16 sites
that alias it (`const _t = $t;` in `AssistantMessage.svelte`).

Translation calls are therefore unchecked, and any typo in a call's arguments
is invisible to the type checker. The remaining 33 errors and 201 warnings in
the report are unrelated and out of scope here.

## Cause

```ts
export const t = derived(_tick, () => i18next.t.bind(i18next) as TFunction);
```

`derived` has two overloads. The first is for callbacks that return a cleanup
function:

```ts
derived(stores, fn: (values, set, update) => Unsubscriber | void, initial?): Readable<T>
```

`TFunction` is assignable to `Unsubscriber` (`() => void`), so the callback
matches that overload. In it `T` is only inferable from the `set`/`update`
parameters, which are unused, so `T` falls back to `unknown`.

Minimal reproduction against the installed Svelte types:

```ts
derived(_tick, () => 'x')               // Readable<string>
derived(_tick, () => (s: string) => s)  // Readable<(s: string) => string>
derived(_tick, () => () => 'x')         // Readable<unknown>
```

## Approach

- Back `t` with a `writable<TFunction>` initialised from `i18next.t.bind(i18next)`
  and refreshed in the existing `languageChanged` handler, exposed as
  `readonly(tStore)` so the public surface stays a read-only store.
- Drop the internal `_tick` store; the handler now updates `tStore` directly.
  Subscribers are still notified on every language change, which is what
  re-renders translated text.
- No component changes: consumers only ever read `$t(...)`.

## Validation

- `npm run check`: 1539 → 33 errors, 201 warnings unchanged, **zero** new
  diagnostics; every `$t`/`_t` unknown diagnostic disappears and the remaining
  33 are byte-for-byte the pre-existing ones.
- `npm run build`: succeeds.
- Runtime check of the compiled module (English lookup, interpolation,
  subscriber notification on `changeLocale`, `locale` update, German lookup
  after switching) passes.

## Follow-up

The remaining 33 type errors and 201 warnings are tracked and fixed in
`docs/issues/2026-12-06-frontend-diagnostics-cleanup.md`, on the same branch.
