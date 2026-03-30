---
id: rate-limiting
title: Rate limiting basics
tags: [reliability, api]
---

## Purpose

Rate limiting protects services from abuse and overload by bounding how many requests a client can make in a window. It improves fairness and stability under traffic spikes.

## Common algorithms

Token bucket and sliding window counters are widely used. Combine limits per IP, per user, and per API key depending on threat model and product needs.
