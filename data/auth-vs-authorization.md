---
id: auth-vs-authorization
title: Authentication vs authorization
tags: [security, identity]
---

## Definitions

Authentication answers “who are you?” (identity proof). Authorization answers “what are you allowed to do?” (permissions). A user can be authenticated but not authorized for a resource.

## Typical patterns

Log in with credentials or SSO (authentication), then enforce roles or scopes on API routes (authorization). Confusing the two leads to security gaps such as checking identity without verifying permissions.
