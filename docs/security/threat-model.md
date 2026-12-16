# System-Level Threat Model

Status: Draft | Owner: TBD | Review date: TBD | Scope / revision: TBD

## Scope and assumptions
Identify systems, environments, exclusions, data classification, attacker capabilities, and uncertainty. Assess proposed design separately from observed implementation.

## Assets and security objectives
| Asset | Classification | Security objective | Owner |
|---|---|---|---|

## Data flows and trust boundaries
| Flow ID | Source | Destination | Data | Boundary / identity | Protection / evidence |
|---|---|---|---|---|---|

Add a DFD with external entities, processes, stores, flows and named trust boundaries. Include administrative, build, dependency, and AI tool paths where applicable.

## Threat register (STRIDE and abuse cases)
| Threat ID | Asset / flow | Scenario | Preconditions | Impact | Likelihood / confidence | Risk | Control / requirement | Verification | Owner / disposition |
|---|---|---|---|---|---|---|---|---|---|

Use a documented risk rubric; uncertain likelihood is not low risk. Include tenant isolation, supply chain, resource abuse, privacy, prompt injection and excessive agency when applicable.

## Mitigation and residual risk
Trace controls to APP-SEC IDs and feature requirements. Record explicit owner approval, expiration and compensating controls for permitted exceptions. Agents cannot accept risk.

## Review triggers
New trust boundaries, privileged actions, sensitive data, identity changes, external integrations or material deployment changes require review. Feature-level threats belong in the feature artifacts; link them here.
