---
id: TECH-011
title: API側の認証実装方針
status: approved
relations:
  requires: [TECH-020]
  refines: [platform::REQ-001:AC-01]
tests:
  - path: tests/test_session.py
    covers: [platform::REQ-001:AC-01]
    command: backend
---

# TECH-011 API側の認証実装方針

## Context

apiでREQ-001を実装する。
