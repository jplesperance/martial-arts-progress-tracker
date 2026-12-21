# Shared Domain Model

Status: Approved | Owner: Jesse Lesperance | Last reviewed: 2026-12-16

## Domain vocabulary
| Term | Definition | Source | Owner |
|---|---|---|---|
| Style curriculum | A style's forms, drills, form competency levels, style ranks, and progression criteria | Phase 2 and 9 decisions | Instructor for the style |
| Form competency | A student's attained competency level for a specific form | Phase 9 decision | Instructor confirms promotions |
| Style rank | A student's attained level in a martial arts style, determined by competency in its forms | Phase 9 decision | Instructor owns the style's ranking rules |
| Practice plan and log | Planned and completed activities for a session in one style | Phase 3 and 5 decisions | Student |
| Weekly assessment | Instructor scores and explicit gate decisions for style-rank progression, based on recorded practice alongside full-form repetition and sectional refinement records | Phase 3, 5, 7 and 9 decisions | Instructor for the style |
| Promotion | A completed advancement that remains in history after criteria change | Phase 3 and 9 decisions | Confirming instructor |

## Entities and aggregates
| Entity / aggregate | Identity | Invariants | Lifecycle | Owning component | Classification |
|---|---|---|---|---|---|
| Style and curriculum | Style | Each style has its own curriculum and ranking rules | Created fresh by its instructor. Revised rules apply to current progression immediately. | Application, with instructor maintenance | Pending review |
| Form and drill | Activity in a style | Each form has competency levels. Full-form, section, and drill repetitions have distinct meanings. | Defined in the curriculum and referenced by plans and logs | Application, with instructor maintenance | Pending review |
| Practice session | Student, selected style and session | One style, planned and actual activities, sectional refinement types where applicable | Planned from a template, completed and entered in the log, optionally exported to Markdown | Application, with student entry | Private practice data |
| Student progression | Student, style, and form where applicable | Track form levels and style rank. Evaluate full-form, section, and required refinement minimums for each form. Repetitions from earlier levels do not carry forward. | When a form advances, begin a new counting period for that form only. Preserve other forms' counts and all raw practice history. | Application, based on student logs and instructor decisions | Private progress data |
| Assessment and promotion evidence | Student, style and assessment or promotion | Required gates for advancement are met in one assessment. Preserve completed promotions. | Weekly evidence is pruned upon advancement under APP-SEC-006. Retain final passed and superseded scores and gate decisions. | Application. The video itself remains with its YouTube owner. | Private assessment data |

## Relationships and boundaries
A style has multiple curriculum activities and its own ranking rules. A student has
progress for each style they practice and competency in the individual forms. Form
competencies determine eligibility for style rank. Weekly assessments address style-rank
progression. They consider full-form repetitions and sectional refinement records, and a
qualifying assessment must meet all required style gates together. Form-level
repetition criteria include full-form totals, section totals, and minimums for
required refinement types. Each form section has its own refinement areas. The
instructor confirms style-rank advancement. The exact rank mapping remains open.

Example Level 1 SLT target: 15 complete-form repetitions and three repetitions of
each section. At least one of the three repetitions per section must focus on
structural, power, or energy refinement. Any one of those focus categories satisfies
this requirement.

The instructor maintains the curriculum and assesses performance. The student owns
their practice records. Recording references and grades are visible to the recorded
student and applicable style instructors. The app is authoritative for practice,
grading and promotion records. Obsidian holds exported log copies, and YouTube hosts
the video under its own access controls.

## State transitions
| Entity | From | Event / condition | To | Authorization / invariant |
|---|---|---|---|---|
| Form competency | Working toward the next form level | Full-form, section, and required refinement minimums met | Eligible for the next form level | No excess repetitions of another form can satisfy these minimums. On form advancement, only this form starts a new count. |
| Style-rank progression | Working toward the next rank | Current rank criteria met, including all applicable gates in a single weekly assessment | Ready to advance | An instructor must confirm the rank change. |
| In-progress competency | Ready or in progress | Instructor revises a threshold or gate | Re-evaluated under current criteria | Revised rules apply immediately. A changed gate requires a new assessment under the revised criteria. Preserve the original assessment as historical evidence. |
| Promotion | Ready to advance | Authorized instructor confirms advancement | Completed promotion | Later curriculum edits do not revoke or rewrite it. |
| Recovered promotion | An older backup is restored | Authorized instructor reconstructs a known prior promotion from available records | Previously attained rank recorded as recovered | Preserve the promotion note and disclose any missing qualification evidence. A recovered record cannot be used as a passed weekly assessment. |

## Data lifecycle
| Data class | Collection purpose | Access | Retention / deletion | Recovery |
|---|---|---|---|---|
| Planned and actual practice, full-form counts, sectional refinement | Compare plan to actual practice and support progression and later planning | Student account for entry. Broader visibility of written practice records is open. | Earlier repetitions remain history after promotion and do not count for the next level. | Manual backup. Written logs can be exported to Obsidian. |
| Weekly assessment scores and video references | Evaluate progression gates | Recorded student and any instructor of the style | On advancement, retain the scores and gate decisions of the final passed assessment and any assessment superseded by a gate change. Remove other scores and all video links for the completed level. | Manual backup. Older copies can retain evidence until replaced. |
| Completed promotion | Record attained competency or rank and why it was awarded | Applicable student and instructor roles; final access rules to be confirmed | Preserve after curriculum changes. Markdown export may include the promotion note. | Manual backup and exported promotion note where available |

## Shared contracts and migrations
Curriculum rules and historical promotion evidence need distinct lifecycles. Decide the
representation of rule revisions and completed promotion evidence during design.
This model defines responsibilities and constraints ahead of the physical schema.

## Decisions and unknowns
- Confirmed: separate style rank and form competency, required full-form and sectional
  refinement minimums, reset only for the advancing form, and fresh assessments after
  gate changes with the original assessment retained as historical evidence.
- Open for curriculum configuration: the exact mapping of form competency to style
  rank. See the [application requirements](requirements.md#requirements-registry).
