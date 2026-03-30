---
id: secrets-handling
title: Secrets handling for services
tags: [security, operations]
---

## Storage

Keep secrets out of source control. Load from a secret manager or environment injected at deploy time. Rotate keys periodically.

## Runtime

Read secrets once at startup when possible; avoid printing them in logs or exceptions. Separate configuration for development and production.
