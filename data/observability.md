---
id: observability
title: Observability basics
tags: [operations, logging]
---

## Three pillars

Metrics, logs, and traces help understand system behavior. For APIs, pair request identifiers with structured logs, latency histograms, and error rates.

## Practical guidance

Log one line per request with `request_id`, route, status, and duration. Avoid logging secrets or full payloads in production.
