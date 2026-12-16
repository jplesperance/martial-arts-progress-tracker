# Application Architecture

Status: Draft | Owner: TBD | Last reviewed: TBD | Evidence revision: TBD

## Architectural drivers
Reference requirement IDs, constraints, quality attributes, and security assumptions. Separate approved decisions from candidate designs.

## System context
Describe actors, external systems, data and trust boundaries. Replace this placeholder with a verified or explicitly proposed Mermaid diagram.

```mermaid
flowchart LR
    U[Actor TBD] --> S[System TBD]
    S --> E[External dependency TBD]
```

## Component / runtime inventory
| Component | Responsibility | Interface | Data owned | Trust zone | State / evidence |
|---|---|---|---|---|---|

## Deployment and operations
Environments, network boundaries, identity, configuration, secrets, runtime dependencies, health, backups and recovery. Record unknowns.

## Cross-feature contracts
| Contract | Owner | Consumers | Version / source | Change strategy |
|---|---|---|---|---|

## Quality attributes and tradeoffs
| Attribute / requirement | Design tactic | Verification | Risk |
|---|---|---|---|

## Decisions and uncertainties
Link accepted ADRs under `adr/`; list proposed alternatives and blocking decisions separately. Link domain model and threat model. Avoid inventing components or implying an unimplemented design is deployed.
