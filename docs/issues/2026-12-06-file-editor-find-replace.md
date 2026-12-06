# Issue: Find and replace inside the file editor

> Design record. `1-kabir/computer` has GitHub Issues disabled, so fork issues
> are recorded here in-repo. Status: **OPEN**
> Branch: `vibe/file-find-replace-cf69e1`

- **Filed:** 2026-12-06
- **Severity:** low (feature) — contained to the file editor
- **Upstream:** cross-file pending — this integration's GitHub App cannot open
  issues on `open-webui/computer`

## Problem

Opening a file in the file explorer gives a CodeMirror source view, but
`Ctrl+F` / `Cmd+F` does nothing inside it. The browser's native find bar is the
only option, and it cannot replace text: users must find a match by scrolling
and edit it by hand.

The search commands are already wired into the editor keymap, but the search
state extension that backs them is never installed, so the shortcut falls
through silently.

## Motivation

Find-and-replace is a baseline editing operation. Without it, renaming an
identifier across a large file, or auditing every occurrence of a string, is
slow and error-prone. The rest of the editor already ships autocomplete,
folding, and multi-cursor selection, so search is the obvious gap.

## Approach

- Install CodeMirror's `search()` extension (find + replace panel) in the file
  editor and theme it with the app's CSS variables so it matches light/dark.
- `Ctrl+F` / `Cmd+F` opens the panel with find and replace fields, including
  when focus is elsewhere on the active tab, by handling the shortcut at the
  component level and only when the tab is the active tab of the active pane.
- Delegate to the editor's own keymap when the editor already has focus so the
  two paths never fight.
- When the active tab renders a read-only preview instead of source (markdown
  preview, JSON tree, HTML/SVG preview), switch to the source view and open the
  panel — the same mode switch the global search already performs when jumping
  to a match in those files.
- Never hijack the shortcut while the user is typing in an input, textarea, or
  contenteditable field, so sidebar filters, the terminal, and the markdown
  WYSIWYG keep their own `Ctrl+F` behaviour.
- Add a toolbar find button for discoverability.
- Leave the browser's native find alone for content with no source view
  (images, PDFs, office documents, the CSV table, and diff view).
- Localize the panel labels through the existing i18n catalogue; untranslated
  locales keep the English fallback.

## Out of scope

- Incremental search across all open tabs or workspaces (covered by the
  existing global search).
- Find/replace inside the markdown WYSIWYG (tiptap) surface itself; the panel
  operates on the raw source view.
- Backend, API, or persistence changes.
