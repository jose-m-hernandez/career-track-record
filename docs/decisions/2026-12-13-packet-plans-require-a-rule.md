# Packet plans require a rule

Date: 2026-12-13

> **The rule.** A packet plan must contain at least one rule. Freeze
> refuses a plan with an absent or empty rules block.

A packet round uses controls to decide which reads count toward its rules.
Requiring a rule catches a missing verdict condition before any reads run.
