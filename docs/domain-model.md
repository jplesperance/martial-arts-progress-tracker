# Shared Domain Model

Status: Draft | Owner: TBD | Last reviewed: TBD

## Domain vocabulary
| Term | Definition | Source | Owner |
|---|---|---|---|

## Entities and aggregates
| Entity / aggregate | Identity | Invariants | Lifecycle | Owning component | Classification |
|---|---|---|---|---|---|

## Relationships and boundaries
Document cardinality, ownership, cross-aggregate references, tenancy, and consistency expectations. Add a conceptual ER diagram only when relationships are known.

## State transitions
| Entity | From | Event / condition | To | Authorization / invariant |
|---|---|---|---|---|

## Data lifecycle
| Data class | Collection purpose | Access | Retention / deletion | Recovery |
|---|---|---|---|---|

## Shared contracts and migrations
Identify schema ownership, compatibility, concurrency, and migration coordination. Defer feature-specific physical schema and indexes to feature plans unless needed to resolve a cross-feature contract.

## Decisions and unknowns
Reference requirement IDs, ADRs and feature specs. Label proposed, implemented and verified states separately.
