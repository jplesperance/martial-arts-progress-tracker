# Product Vision

Status: Approved | Owner: Jesse Lesperance | Last reviewed: 2026-12-16

## Problem and opportunity

The project initiator practices multiple martial arts styles and plans and tracks sessions,
katas, and drills in spreadsheets. Assembling session plans manually makes it hard to tell
whether practice is balanced across the curriculum. Quantifying and visualizing practice
has depended on spreadsheet macros that break when sheet structures change.

The application is a revamp of the earlier Wing Chun tracker. Its vision is to give a
practitioner one place to plan balanced practice across styles, see what they have
performed, and understand what they still need to demonstrate to advance. Tracking
starts from a chosen point in time. Older records remain available outside the app
for reference or occasional manual entry.

## Users and stakeholders
| Persona / stakeholder | Need | Constraints |
|---|---|---|
| Practitioner (student account) | Plan and record practice, see curriculum coverage, and review grades and advancement across styles | The project initiator uses this account and can see the recordings in which they are the student and the associated grades |
| Instructor (separate account) | Own a style's curriculum and progression standards and grade practice against them | The same project initiator uses this account. Instructor access to recordings and grades is scoped to the styles they instruct. |

The initial release serves one person using two separate accounts with distinct roles.
For each style, instructors provide grades. A recording and its grade are available to
all instructors of that style and to the student shown in the recording. Assignment of
instructors to styles and editing authority among multiple instructors remain open.

## Intended outcomes
| Outcome ID | Outcome | Success measure | Target / baseline |
|---|---|---|---|
| VISION-01 | Plan sessions that support balanced practice across styles | Assess a session plan against agreed curriculum coverage criteria | Current baseline is manual planning. Balance criteria are open. |
| VISION-02 | See practice volume by kata, form, or drill | Compare displayed performance counts with a known practice history | Current baseline relies on spreadsheet macros. |
| VISION-03 | Understand readiness to advance | Compare displayed progress and unmet gates with a sample of recorded performances and grades | Each required form has full-form, section, and refinement minimums. All style-rank gates must be met in one assessment. |
| VISION-04 | Turn a typical practice log into useful feedback for the next session | Time entry of repetitions and meaningful technique observations after a representative one-hour practice | Target five to ten minutes of active entry time. |
| VISION-05 | See what changed after practice and decide what to refine next | Review current form and style progress on the dashboard after saving a log. Review the weekly assessment and prior practice logs to identify a concrete next refinement. | Both progress views reflect the saved session, and the practitioner can name at least one specific refinement to prioritize. |

## Scope and non-goals
- In scope for the first release: create curricula fresh for each style, plan single-style
  sessions by selecting and editing a daily template, log practice and export it as
  Markdown, grade weekly practice using a reference to a private YouTube video, and
  track and confirm advancement. The first release runs on a server on the
  practitioner's home network and is accessed from a computer.
- Outside first-release scope: mixed-style sessions, automatic activity recommendations
  based on assessments or principle coverage, uploading or hosting videos in the app,
  importing curricula or historical practice from the previous tracker, an Android
  app, public deployment, and reversing a confirmed promotion. Android and public
  deployment are future directions.

## User journeys
1. **Plan the upcoming week.** Prepare multiple single-style sessions at the start
   of the week, ideally five days. Current practices share the same high-level
   structure. Each session starts from a template and has its own timed activities
   and technical focus. Editing a session leaves the reusable template unchanged.
2. **Practice and log the session.** Keep a written log for every session. Export it as
   a dated Markdown (`.md`) file that the practitioner places in Obsidian. The log retains
   both the plan and the practice actually completed. Repetitions are reflected as
   soon as they are logged. Log full-form repetitions separately from sectional
   repetitions and their refinement focus. Both count toward their respective minimums.
3. **Review the weekly assessment.** At the end of each week, record a full practice
   session on video. The student pastes a private YouTube link into the assessment.
   An instructor for that style opens it in YouTube, reviews the recording alongside
   full-form repetition and sectional refinement records, grades performance using the
   scale below, and marks the style-rank gates they consider met. The instructor can
   save draft grades while video is missing or inaccessible and finalize after review.
   Use the results to pinpoint what needs work in subsequent sessions.
4. **Review readiness to advance.** Show **Ready to advance** when the student reaches
   the applicable full-form, section, and refinement minimums and the instructor marks every
   required progression gate as met in a single weekly assessment.
   The current style rank stays in effect until an instructor reviews the categories of
   data the promotion removes and acknowledges the deletion before confirming. The
   project initiator may revisit the confirmation policy before a wider launch.

### Example one-hour template

| Block | Minutes | Purpose |
|---|---:|---|
| Preparation | 5 | Joint mobility, warm-up, and stretching |
| Known forms | 15 | Review full forms, refine sections, or develop power |
| New curriculum | 15 | Acquire newer material such as Biu Jee or a weapon form |
| Technical drills | 20 | Equipment, footwork, and solo integration drills |
| Assessment | 5 | Recovery, technical observations, and training log |

The detailed Wing Chun example covers preparation, complete SLT with an emphasis on
relaxation, SLT first-section refinement, Biu Jee opening sequence acquisition,
stationary air punching, wall-bag single punches, wall-bag short-range power, and
forward and backward Biu Ma stepping. Its focus is elbow alignment, neutral wrists,
a stable stance, and minimal shoulder tension. The detailed blocks total 55 minutes
before the template's five-minute assessment block.

Longer-term planning direction: use gaps from weekly progression-gate assessments to
suggest session activities. Associate drills with the principles they develop and use
practice history to suggest drills for underrepresented principles over time. Sectional
repetitions and their refinement types will inform later AI-assisted planning for
performance lapses and gaps in principles practiced. Release timing and the rules for
judging principle coverage are open.

### Instructor performance scale

| Score | Interpretation |
|---:|---|
| 1 | Major technical breakdown |
| 2 | Inconsistent execution requiring frequent correction |
| 3 | Competent execution with occasional errors |
| 4 | Consistent execution with minor errors |
| 5 | Controlled, repeatable and technically proficient |

The instructor records the score and explicitly determines whether each progression
gate is met. Gates met in different assessments cannot be combined for advancement.

## Constraints and risks
Practice logs count individual performances of forms, sections, and drills within a
session. Advancement requires both the full-form and the applicable sectional refinement
minimums. Only the form that advances starts a new counting period. Each style-rank level
has required progression gates that must be met before advancement. The initiator's
example for the first level has ten gates, including session
adherence, tension level index, and form recall score. That example does not establish a
fixed gate count for every style or level.

Weekly grading uses a reference to a private full-session YouTube video. The app
restricts access to the reference and grade. The video owner must grant the intended
viewers access separately on YouTube. See [YouTube private-video sharing](https://support.google.com/youtube/answer/157177?hl=en-GB).
Obsidian exports include the practice plan and written log, plus a promotion note
when the instructor confirms advancement. Weekly scores and private video references
are excluded. The same person signs in to the student and instructor accounts using
separate local usernames and passwords. Both accounts can sign in wherever the app
is reachable under the applicable deployment profile.

Keep weekly scores and private video references while a level is in progress. On
confirmed advancement, retain the scores and gate decisions from the final passed
assessment as promotion evidence. Also retain scores and gate decisions from assessments
superseded by a gate change, as history. Remove other weekly scores and all video references
for the completed level from the app, including references on retained assessments.
Older manual backups may retain removed evidence until replaced by a new backup.

Home-network workflows remain available during an internet outage while the home
server is reachable. Viewing a video still depends on reaching YouTube. The user
can tolerate up to one week of lost app history and expects to reconstruct written
practice records from Obsidian exports. For the first release the operator runs an
Ubuntu backup command to write to an external USB drive, preferably scheduling it
with cron. A backup log is sufficient for monitoring. After a restore, the operator
can manually re-enter newer promotions from their records. Record the restored
rank and promotion note and document any gap where qualification evidence is
unavailable. The detailed restore procedure and schedule remain open.

## Approval
| Decision | Owner | Date | Evidence |
|---|---|---|---|
| Confirmed Phase 1 direction: multi-style revamp, balanced practice planning, and advancement informed by performance counts and required graded gates | Project initiator | 2026-12-16 | Phase 1 inception responses |
| Confirmed Phase 2 roles: separate student and instructor accounts for one person, instructor ownership of style curricula and standards, instructor grading, and style-scoped access for instructors plus the recorded student | Project initiator | 2026-12-16 | Phase 2 inception responses |
| Confirmed Phase 3 decisions: single-style sessions, daily practice templates, written logs for every session, weekly full-session video grading, and separate repetition and grading criteria for advancement | Project initiator | 2026-12-16 | Phase 3 inception responses |
| Confirmed Phase 3 follow-up: show readiness and require instructor confirmation before advancing a level, and export session logs as Markdown files | Project initiator | 2026-12-16 | Phase 3 follow-up responses |
| Confirmed Phase 4 scope: editable daily templates, references to private YouTube videos, and curricula built fresh in the app | Project initiator | 2026-12-16 | Phase 4 inception responses |
| Confirmed Phase 5 decisions: plan the week ahead, keep session edits independent of templates, log planned and actual practice, count only full forms for advancement, record sectional refinement types, and have instructors score performance and mark gates as met | Project initiator | 2026-12-16 | Phase 5 inception responses |
| Confirmed Phase 5 follow-up: apply a separate full-form repetition minimum to each required form and require all gates to be met in one weekly assessment | Project initiator | 2026-12-16 | Phase 5 follow-up responses |
| Confirmed Phase 6 deployment context: home-network server and computer access for the first release, with Android and public deployment deferred | Project initiator | 2026-12-16 | Phase 6 inception response |
| Confirmed Phase 6 targets: home-network availability during internet outages, five to ten minutes of log entry after a typical practice, and tolerance for up to one week of history loss | Project initiator | 2026-12-16 | Phase 6 follow-up responses |
| Confirmed Phase 7 decisions: separate local credentials, restricted Markdown export with promotion notes, retain the final passed assessment after promotion, and use manual backup for the first release | Project initiator | 2026-12-16 | Phase 7 inception responses |
| Confirmed Phase 7 follow-up: keep the final passed scores and gate decisions without the video reference, and permit older backups to retain removed evidence until replacement | Project initiator | 2026-12-16 | Phase 7 follow-up responses |
| Confirmed Phase 8 decisions: React UI, Python backend and SQLite persistence, packaged with Docker on Ubuntu, with manual backups to an external USB drive | Project initiator | 2026-12-16 | Phase 8 inception responses |
| Confirmed Phase 9 decisions: form competency determines style rank, earlier levels' full-form repetitions do not carry forward, and revised rules apply to in-progress advancement while completed promotions are preserved | Project initiator | 2026-12-16 | Phase 9 inception responses |
| Confirmed Phase 9 follow-up: weekly assessments support style rank and consider full-form repetition and sectional refinement records. An instructor confirms advancement in style rank. | Project initiator | 2026-12-16 | Phase 9 follow-up responses |
| Confirmed Phase 9 refinement: sectional and refinement minimums supplement full-form minimums, only the promoted form's counts reset, and revised gates require new assessment evidence while the prior assessment remains historical | Project initiator | 2026-12-16 | Phase 9 refinement responses |
| Confirmed Phase 9 closure: any one of the listed refinement categories qualifies for the focused SLT repetition per section, and superseded assessments keep scores and gate decisions after promotion as an exception to cleanup | Project initiator | 2026-12-16 | Phase 9 closure responses |
| Confirmed Phase 10 decisions: student supplies the private YouTube link, instructor can save draft grades pending video review, dated Markdown goes to Obsidian manually, a Ubuntu command backs up to USB with cron preferred, and the app starts without historical data | Project initiator | 2026-12-16 | Phase 10 inception responses |
| Confirmed Phase 11 decisions: backup logging is sufficient, the instructor acknowledges specific data removal before an irreversible first-release promotion, and newer promotions can be reconstructed manually after restoring an older backup | Project initiator | 2026-12-16 | Phase 11 inception responses |
| Confirmed Phase 12 outcomes: complete full promotion in two styles, see dashboard progress after logging, identify one next-session refinement using assessments and logs, and document gaps in recovered promotion evidence | Project initiator | 2026-12-16 | Phase 12 inception responses |

See `requirements.md` for stable cross-feature requirements and `roadmap.md` for delivery sequencing. Do not treat draft objectives as approved requirements.
