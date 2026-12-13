# The walking skill is read only when the person's app is pointed at it

Date: 2026-12-13

## The rule

> **`AGENTS.md` stays the only instruction file an AI app loads on its own. The
> walking skill, `skills/walk-the-method/SKILL.md`, sits in a folder no app
> loads by itself, is followed only when the person or `AGENTS.md` points to
> it, and defers to `AGENTS.md` wherever the two seem to differ.**

## Why

The method's six stages need one set of steps an app can follow from start to
finish, with each step marked as checked by a command, judged by the app or
approved by the person. `AGENTS.md` holds the standing orders for every task,
and putting a whole walk in it would make every small task carry it.

The 2026-10-27 record keeps one instruction file because a second one that an
app loads by itself can drift from the first or turn native loading off. The
skill is placed so it does neither: it is not in any app's own settings
folder, and it says that `AGENTS.md` wins wherever the two seem to differ, so
a drift between them cannot override a standing order. It
uses the `name` and `description` header that several apps read for a skill,
and ties no step to one app.
