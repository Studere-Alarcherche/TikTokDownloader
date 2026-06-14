# Expanded Answer Holdout Suite Design

## Goal

Expand answer quality acceptance from one core mixed case to a small heldout
suite covering the most important operating misjudgments.

## Cases

The default suite now covers:

- competitor price drop + recent ROI raise: mixed price/SKU pressure and scale
  contraction, not direct decay;
- stable CTR + down conversion: post-click acceptance pressure, not image-first;
- down impressions + down spend + stable CTR: scale contraction, not direct
  link decay;
- down CTR + stable conversion: creative or traffic-match check, not
  price-first;
- unclear loss with orders and slow spend: conservative fallback, no strong
  action.

## Contract

Each case checks the final Decision Card, not just retrieval:

- diagnosis rule id;
- judgment terms;
- evidence gap fields;
- recommended action terms;
- forbidden action terms;
- basis layers;
- match reasons;
- review window.

## Boundary

This suite is still deterministic. It does not grade natural-language elegance,
call a model, calculate a score, or modify the diagnosis rules. Its role is to
catch regressions when knowledge structure, retrieval, or output assembly
changes.

## Verification

- A generic knowledge base passes all five cases.
- The current real `AI经营判断核心` passes strict candidate promotion with all
  five cases: 829 active documents and 0 candidate documents.
