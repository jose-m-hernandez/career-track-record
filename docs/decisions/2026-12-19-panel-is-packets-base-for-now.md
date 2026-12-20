# Panel is packet's base for now

Date: 2026-12-19

## The rule

> **`packet` may call `panel`'s private helpers. Panel is packet's base for now.**

## Why

Duet's architecture review of PR 96 counted about 130 uses of other modules' private names, and `packet` calls nine private `panel` helpers. Jose ruled no refactor now.
