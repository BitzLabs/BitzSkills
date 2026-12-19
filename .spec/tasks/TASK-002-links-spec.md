---
id: TASK-002
title: linksとgraphの規範とスキーマを書く
status: done
relations:
  addresses: [REQ-004:AC-01, REQ-004:AC-02, REQ-004:AC-03, REQ-004:AC-04, REQ-004:AC-05]
changes:
  - plugins/bitz-sdd/spec/
  - plugins/bitz-sdd/schemas/
  - .spec/requirements/REQ-004-document-links.md
  - .spec/extensions/bitz-sdd/TASK-002/
x-plan: PLAN-001
x-phase: P1
x-risk: Q1
---
# TASK-002 linksとgraphの規範とスキーマを書く

## Objective

`links`と`graph`の引数、結果の形、つながりの数え方、切れたリンクの正しいパスの決め方を、`plugins/bitz-sdd/spec/`の規範とスキーマに書く。
Core の文書の一覧と関係は、Core 1.1 の文書索引（`bitz index`、ADR-104）から読む（2026-12-19 の利用者の決定）。
別々の担当がfixtureと実装を書いても食い違わない詳しさにする。

## Completion Criteria

- REQ-004の5句が、規範のどこかに対応している
- 作業者と別の担当が規範を検分し、残った重大な指摘がない
- スキーマがDraft 2020-12として妥当である
