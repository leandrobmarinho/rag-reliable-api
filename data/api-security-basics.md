---
id: api-security-basics
title: API security basics
tags: [security, api]
---

## Transport and auth

Use HTTPS everywhere. Authenticate callers with standards such as OAuth2 or API keys over TLS, and authorize every sensitive operation.

## Input validation

Validate and constrain inputs with schemas. Return generic errors to clients while logging detailed diagnostics server-side with correlation IDs.
