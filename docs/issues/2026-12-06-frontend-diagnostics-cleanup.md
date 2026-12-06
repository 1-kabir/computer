# Issue: frontend `svelte-check` diagnostics (33 errors, 201 warnings)

> Design record. `1-kabir/computer` has GitHub Issues disabled, so fork issues
> are recorded here in-repo. Status: **OPEN**
> Branch: `vibe/i18n-store-typing-cf69e1` (continues the `$t` typing work)

- **Filed:** 2026-12-06
- **Severity:** medium (type errors hide real bugs; a11y warnings affect UX)
- **Follows:** `docs/issues/2026-12-06-i18n-store-typing.md`

## Problem

With the `$t` store typed (`2026-12-06-i18n-store-typing.md`), `svelte-check`
still reported 33 errors and 201 warnings. The errors were real type mismatches
and a few latent runtime bugs; the warnings mixed accessibility problems,
stale Svelte 4 idioms, and Tailwind CSS false positives.

## Errors

- `apis/files.ts`, `apis/state.ts`, `DirectoryPicker.svelte`, `SaveDialog.svelte`
  read directory/search payloads as `unknown`, forcing casts and duplicate local
  `DirEntry` shapes. Add `DirectoryEntry` / `DirectoryListing` / `SearchResult` /
  `WelcomeSuggestion` and type the API helpers.
- `preview/SqliteView.svelte` imported `sql.js`, which ships no types. Add
  `src/sql.js.d.ts` with the small surface actually used (`initSqlJs`,
  `Database.exec`).
- `Terminal.svelte` passed `macOptionClickForceSelection`, a typo that xterm
  silently ignores; the option is `macOptionClickForcesSelection`, so the
  intended mac behaviour now actually applies.
- `GitBar.svelte` called `checkoutPullRequest(pr)` where `pr` was a union with
  `null` and passed raw `MouseEvent`s to handlers typed for other events.
- `ChatInput.svelte` / `markdown/RichTextEditor.svelte` re-assigned
  `lowlight.highlight` with a hand-written options type that did not match
  lowlight's; derive it with `Parameters<typeof lowlight.highlight>[2]`.
- `ChatPanel.svelte` read `chatId` inside a `setTimeout` callback; capture it
  (`const activeChatId = chatId`) so the value cannot change under the timer.
- `Admin/Agents.svelte` keyed icon/label maps were missing `antigravity`,
  `kilo`, `command_code`. `Admin/Web.svelte` indexed `config` with a
  `web.search_provider` key that the index signature does not cover.
- `routes/+layout.svelte` assigned `cfg.auth_mode` to a `'password' | 'pam'`
  state; narrow it. `stores.ts` built a home group literal without the required
  `tabHistory`. `chat/UserMessage.svelte` indexed `meta?.files.length` without
  optional chaining. `markdown/BlockRenderer.svelte` passed `list.start`
  (`number | boolean | undefined`) to `start` on `svelte:element`.

## Warnings

- **a11y labels (48).** Form labels were siblings of their controls rather than
  associated, or had no control at all. Real controls now use `id` + `for`
  (`cc-…`, `ec-…`, `cu-…`, `eu-…`, `cb-…`, `ts-…` prefixes); caption labels
  followed by a hint paragraph were converted to `<div>`s; icon-only buttons
  got `aria-label` + `title` (new keys `chat.stopGenerating`, `chat.dictate`,
  `plusMenu.more`).
- **a11y click handlers (18).** Non-interactive elements with `click` handlers
  are now `role="presentation"` where the element is only a backdrop/menu
  shell, and `role="button"` + `tabindex` + `onkeydown` where the element is
  genuinely actionable (file rows, stage checkboxes, sidebar entries).
  `AskUserCard` moved its click handler onto the radio input, and
  `SidebarFooter` no longer nests a `<button>` inside a `<button>`.
- **a11y autofocus (11).** Explicit `<!-- svelte-ignore a11y_autofocus -->`
  with the focus kept: these are single-field dialogs where focusing the field
  is the expected behaviour.
- **`state_referenced_locally` (35).** Initializers now read prop values
  through `untrack(() => …)` (deliberate one-shot snapshots) or `$derived`
  where the value should track the prop.
- **`non_reactive_update` (8).** Bound elements that are read in effects are
  declared as `let el: T | undefined = $state()`.
- **`svelte:self` (8) / `svelte:component` (1).** Replaced with self-imports and
  a `{@const}` component reference.
- **self-closing non-void tags (13).** `<option />` and `<textarea />` expanded.
- **unused CSS selectors (3).** Kept the rules that are applied outside the
  component scope by marking them `:global(…)` (tab reorder preview) and
  dropped the two dead rules.
- **SSR node placement (1).** Nested node returned from a layout effect.

## CSS diagnostics

The remaining CSS diagnostics (`Unknown at rule @reference`, `@apply`,
`app-region`) come from svelte-check's bundled CSS language service, which ships
stale browser/at-rule data: `@reference` and `@apply` are Tailwind v4
directives and `app-region` is the standardised (Chrome 132+) replacement for
`-webkit-app-region`. They cannot be suppressed per code — `--compiler-warnings`
has no effect on them because they are not Svelte compiler warnings.

`npm run check` therefore runs `svelte-check` with `--diagnostic-sources
"js,svelte"`, and `npm run check:all` keeps the full run (including the CSS
language service) for auditing. `Bar.svelte` also gained the `-webkit-app-region`
form, which both silences the property warning and keeps the window-drag region
working on Chromium versions older than 132.

`tsconfig.json` pins `"types": []`: SvelteKit's generated config always sets
`types: ["node"]` and the project has no Node code, so no `@types/node` is
needed.

## Validation

- `npm run check`: 33 errors / 201 warnings \u2192 **0 errors / 0 warnings**.
- `npm run check:all`: 0 errors, 44 warnings, all of them the Tailwind/Chromium
  CSS false positives described above.
- `npm run build`: succeeds.
- `npx prettier --check`: the files touched here are formatted; the 11 files
  that are still reported are unformatted on `main` as well.
- A `file:///` markdown link and the editor's new find panel were smoke-tested in
  jsdom during the earlier phases of this branch.

## Out of scope

- Pre-existing Prettier violations in 11 files that this change does not touch.
