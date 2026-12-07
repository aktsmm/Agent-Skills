---
name: code-simplifier
description: Guide for simplifying and refining code after coding sessions. Use when cleaning up complex code, reviewing PRs for readability, or applying consistent refactoring patterns. Triggers on simplify code, refactor, clean up, code review, コード整理, リファクタ, 複雑さ削減, コードレビュー.
argument-hint: "整理したいコードや PR、気になる複雑さ"
user-invocable: true
disable-model-invocation: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# Code Simplifier

A guide for simplifying and refining code while preserving functionality.

## When to Use

- **Refactor**, **simplify code**, **clean up**, **code review**
- After completing a coding task or writing a logical chunk of code
- Cleaning up complex PRs before review
- Refactoring code for better readability and maintainability

## Core Principles

- **Preserve functionality**: change how, never what. Run the existing tests before and after.
- **Apply project standards**: follow configured standards (CLAUDE.md, AGENTS.md, .editorconfig, linters) over personal preference.
- **Clarity over brevity**: no nested ternaries or overly compact one-liners; remove comments that only restate the code. Do not over-simplify (clever solutions, merged concerns, removed helpful abstractions, harder debugging).
- **Focus scope**: only refine recently modified code unless a broader scope is explicitly requested.

## Equivalence Traps

See [references/refactoring-patterns.md](references/refactoring-patterns.md) for the list of simplifications that look equivalent but change behavior; check it before applying a change.

## Done Criteria

- [ ] All tests pass after refactoring; no functionality changed
- [ ] Code follows project standards
- [ ] Comments updated where logic changed
