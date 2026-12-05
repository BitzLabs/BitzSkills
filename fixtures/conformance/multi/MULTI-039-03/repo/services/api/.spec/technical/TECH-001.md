---
id: TECH-001
title: API側の実装方針
status: approved
relations:
  refines: [platform::REQ-001]
tests:
  - path: tests/test_login.py
    covers: [platform::REQ-001:AC-01, platform::REQ-001:AC-02]
    command: absent
---

# TECH-001 API側の実装方針

## Context

API側の実装方針を定める。
