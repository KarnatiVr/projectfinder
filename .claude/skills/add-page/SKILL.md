---
name: add-page
description: Add or restyle a page or component in the Karma Sphere website so it matches the rest. Use for any visible change.
---

1. Put it in `src/pages/<area>/`, and add the route in `src/App.tsx`. Pages that need an account go under `<SignedIn />`.
2. Read with `useLoad`, write with `useSubmit`. Show `Loading`, `Problem` and an `Empty` state that says what to do next.
3. Build from what exists first: `.box`, `.row`, `.stack`, `.cards`, `.columns`, `.button`, `.tag`, `.list`, and the
   fields in `src/components/Fields.tsx`. Use the colour variables, never a new hex value.
4. One `h1`, one main button, and at most one `.frame`.
5. Write for a beginner who isn't a developer yet, with none of the slang CLAUDE.md lists: say what happens, keep the same word for the same thing ("Ask to join" is always that), and make
   errors say how to fix them. Anything that can't be undone uses `ConfirmButton`.
6. Check with the keyboard only, at 1280px and at 390px. Nothing may scroll sideways, and buttons are at least 44px high.
