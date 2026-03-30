---
id: jwt-basics
title: JWT basics
tags: [security, tokens]
---

## Structure

A JSON Web Token (JWT) commonly has three parts: header, payload, signature. The payload carries claims such as subject and expiry. Integrity is provided by a signature using a shared secret or asymmetric keys.

## Verification

Always verify signature, issuer/audience if configured, and `exp` before trusting claims. JWTs are not a substitute for secure storage on the client; treat them as bearer credentials.
