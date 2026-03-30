---
id: secure-llm-apps
title: Secure LLM application design
tags: [ai, security]
---

## Data handling

Treat prompts and model outputs as sensitive. Minimize personal data sent to third-party models; apply retention policies and access controls on logs.

## Abuse and safety

Add rate limits, content policies, and monitoring for prompt injection attempts. Never expose raw system prompts or secrets via the model interface.
