# Issue: Typing in the folder picker navigates the picker

> Design record. `1-kabir/computer` has GitHub Issues disabled, so fork issues
> are recorded here in-repo. Status: **OPEN**
> Branch: `vibe/file-picker-typing-guard-cf69e1`

- **Filed:** 2026-12-06
- **Severity:** medium (bug) — data entry is interrupted by unintended navigation

## Problem

The folder picker (`DirectoryPicker`, used when adding or choosing a workspace
folder) installs a window-level key handler for directory navigation. It only
exempts the editable path bar, so keystrokes typed into any other text field in
the dialog are also treated as navigation:

- `Backspace` in the inline **New folder** name field goes to the previously
  visited directory instead of deleting a character.
- `ArrowUp` / `ArrowDown` move the folder-list selection while editing the name.
- `Enter` confirms the folder name *and* navigates into the highlighted folder.
- `Escape` cancels the name field *and* closes the whole dialog.

Reported as: creating a folder in the explorer, typing a name, pressing
`Backspace`, and the current directory jumps one level up.

## Motivation

A focused text field owns its keystrokes. Navigation shortcuts belong to the
list, not to the field the user is typing in. The same report assumed the bug
would also hit renaming; the fix should make the exemption structural rather
than special-casing one field.

## Investigation

The only `Backspace` → parent-directory behaviour in the frontend is this
handler:

- `cptr/frontend/src/lib/components/DirectoryPicker.svelte` — `handleKeydown`
  attached with `<svelte:window>`, `case 'Backspace'` calls `goBack()`.
- `SaveDialog` handles `Escape`/`Enter` only, `WorkspacePicker` handles arrows
  and `Enter`, and the Files-tab explorer (`FileBrowser`) installs no
  window-level key handler, so its inline new/rename fields are not affected by
  this path.

## Approach

- Ignore the picker's window-level navigation keys when the event originates
  from a text-entry target (`input`, `textarea`, `select`, contenteditable),
  mirroring the existing `editingPath` exemption. This covers `Backspace`,
  arrows, `Enter`, and `Escape` for every field in the dialog, not just the one
  that was reported.
- Let the inline **New folder** field consume `Enter`/`Escape` itself
  (`preventDefault` + `stopPropagation`, as the path-bar editor already does),
  so confirming or cancelling the name no longer drives the list or closes the
  dialog.

## Out of scope

- Keyboard navigation redesign for the picker or the file explorer.
- Chat/tab rename prompts, which use the browser's native prompt.
