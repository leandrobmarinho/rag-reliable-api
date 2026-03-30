---
id: logging-practices
title: Structured logging practices
tags: [operations]
---

## Structure

Prefer JSON or key–value logs for machine parsing. Include stable field names: `level`, `timestamp`, `request_id`, `service`, `message`.

## What to avoid

Do not log credentials, tokens, or full credit card numbers. Redact or hash identifiers where regulations require minimization.
