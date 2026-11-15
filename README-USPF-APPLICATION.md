# USPF Changemaker Challenge application guide

This document is a working draft for completing the [USPF Changemaker Challenge application form](https://uspf.innox.africa/apply/universal-service-provision-fund/changemaker/form) for Nelsonict AI.

Do not submit this document as-is. Replace every item marked `[CONFIRM]` or `[INSERT]` with verified information, check the portal's current field limits, and attach the requested evidence.

## Recommended positioning

**Project name:** Nelsonict AI — Private Offline AI and Voice Access for Inclusive Digital Learning

**Primary challenge area:** Digital Inclusion & Assistive Technologies for Persons with Disabilities

**Secondary relevance:** Digital Education, Skills & E-Learning for Underserved Communities

**Applicant type:** `[CONFIRM: Nigerian-registered startup / social enterprise / innovator team]`

**Current stage:** Working prototype / MVP. The repository contains a deployable local AI application with document retrieval, local GGUF inference, accounts, offline storage, and offline audio transcription support.

## Applicant details to prepare

Complete these from official records; do not guess them in the portal.

- Applicant or organisation legal name: `[INSERT]`
- CAC registration number, if applicable: `[INSERT]`
- Organisation website: `[INSERT]`
- Applicant email and phone: `[INSERT]`
- Founder / authorised representative: `[INSERT]`
- State, LGA, and geopolitical zone: `[INSERT]`
- Number of full-time and part-time team members: `[INSERT]`
- Team members and roles: `[INSERT]`
- Female leadership, PWD participation, or underserved-zone representation: `[CONFIRM and describe only if applicable]`
- Ownership and Nigerian residency details: `[CONFIRM]`

The public programme brief says applicants should be Nigerian-focused, majority-owned or led by Nigerian citizens resident in Nigeria, and should apply as a committed team of 2–5 core members. Confirm the live portal and official programme communication before submission.

## Draft project description

### One-sentence summary

Nelsonict AI is a privacy-preserving, offline-first AI assistant that helps schools, community ICT centres, small organisations, and underserved users learn from local documents and communicate by voice without depending on continuous internet access or sending sensitive information to a cloud AI provider.

### Problem

Many learners, teachers, community workers, and small organisations outside well-connected urban settings face a combination of high data costs, unreliable connectivity, intermittent power, limited digital skills, and privacy concerns. Cloud-only AI tools are difficult to use consistently in these environments and can be unsuitable for confidential educational, organisational, or community information. Users who prefer speaking rather than typing also need accessible voice interaction that works with limited connectivity.

### Solution

Nelsonict AI runs on a local computer or server. It provides:

- local language-model inference using GGUF models;
- document upload and retrieval for PDF, DOCX, TXT, Markdown, CSV, and XLSX files;
- source-linked answers so users can verify important information;
- local accounts, permissions, backups, and SQLite storage;
- offline browser voice recording and local Whisper transcription;
- a responsive interface suitable for a school, community ICT centre, or small organisation;
- optional public-document deployment without exposing private knowledge bases.

The product is designed to continue operating after installation when internet access is unavailable. Internet is only needed initially to install software and obtain models, unless the deployment operator transfers those assets by local media.

### Why this fits USPF

The project uses ICT as a core enabler of inclusion and education. It reduces dependence on cloud connectivity, supports voice-based interaction, keeps sensitive documents on local infrastructure, and can provide an affordable knowledge and learning assistant for community locations where bandwidth is expensive or unreliable. It can also support users with different literacy, typing, or accessibility needs when deployed with appropriate local-language content and user testing.

## Suggested application answers

### What problem are you solving?

Underserved communities often cannot rely on cloud AI or large online learning platforms because internet access is costly, unstable, or unavailable. Teachers, learners, community organisations, and small teams need practical access to their own learning materials and operational documents without uploading them to an external provider. People who find typing difficult also need a dependable voice-to-text pathway. Existing solutions frequently require continuous connectivity, expose data to third parties, or are too complex for modest local infrastructure.

### What is innovative about the solution?

Nelsonict AI combines local generative AI, retrieval from user-controlled documents, evidence-linked answers, offline voice transcription, and administrative privacy controls in one deployable system. The innovation is not simply a chatbot: it is an offline operating model for useful AI in low-connectivity settings. The system can run on a local computer or LAN, use CPU inference, preserve documents in local storage, and keep working when the internet is unavailable.

### Who benefits?

Initial target users are `[INSERT target community, school, ICT centre, or organisation]`, including teachers, learners, community facilitators, administrators, and users who benefit from voice input. Priority users should be selected from an underserved or low-connectivity Nigerian community and described with evidence rather than broad national estimates.

### Expected impact

During the pilot, the project will measure:

- number of participating users and active users;
- number of learning or organisational documents made searchable locally;
- successful question-answer sessions completed without internet access;
- voice transcription success rate and correction rate;
- time saved finding information in documents;
- user-reported accessibility, usefulness, and confidence;
- service uptime during connectivity interruptions;
- cost per participating site and cost per active user.

Replace these with baseline and target values before submission: `[INSERT baseline]`, `[INSERT 6-month target]`, `[INSERT 12-month target]`.

### Pilot plan: 6–12 months

1. **Months 1–2 — preparation:** confirm pilot sites, conduct user interviews, select safe local content, validate hardware, and establish consent and data-protection procedures.
2. **Months 3–4 — deployment:** install Nelsonict AI at `[INSERT number]` pilot sites, configure local models, train facilitators, and test voice input and document retrieval.
3. **Months 5–7 — supervised use:** run structured learning and information tasks, collect usability and accessibility feedback, and improve language, content, and workflows.
4. **Months 8–10 — evaluation:** compare baseline and post-pilot measures, document uptime and operating costs, and test use during network outages.
5. **Months 11–12 — scale preparation:** publish the pilot report, improve deployment documentation, train additional local operators, and prepare a sustainable rollout model.

Adjust the schedule to the portal's requested format and the actual grant period.

### Sustainability

The system is designed for low recurring infrastructure costs: it can run on locally available computers, does not require a per-request cloud AI fee, and stores data in a portable local database. Sustainability options include institutional deployment and support agreements, training and implementation services, partnerships with schools and ICT centres, and grant-funded community access. Any commercial assumptions should be supported by a simple unit-cost model for hardware, installation, training, maintenance, and replacement.

### Risks and mitigation

| Risk | Mitigation |
|---|---|
| Local hardware is too weak | Use smaller quantized models, CPU profiles, and a hardware assessment before deployment. |
| Transcription accuracy varies by accent or language | Test with local speakers, allow correction before sending, collect consented error data, and add language-specific evaluation. |
| Users over-trust AI answers | Show source passages, train facilitators, and require verification for high-stakes information. |
| Sensitive documents are exposed | Use local storage, role-based access, backups, data minimisation, and written site procedures. |
| Power interruptions stop service | Pilot with UPS or solar-backed equipment where needed and record uptime. |
| Low adoption | Co-design with teachers and community users, train local champions, and measure usability continuously. |

## Budget worksheet

Enter actual quotations and keep the totals consistent with the portal and attached budget. Suggested headings:

| Budget item | Purpose | Amount (₦) |
|---|---|---:|
| Local computers / mini-servers | Pilot inference and document storage | `[INSERT]` |
| Power backup / solar support | Maintain service during outages | `[INSERT]` |
| Connectivity for setup and updates | Initial installation and controlled updates | `[INSERT]` |
| Pilot installation and configuration | Site setup and testing | `[INSERT]` |
| Training and accessibility co-design | Facilitator and user training | `[INSERT]` |
| Local content preparation | Safe, structured pilot materials | `[INSERT]` |
| Monitoring and evaluation | Baseline, usage, feedback, and reporting | `[INSERT]` |
| Maintenance and support | Repairs, updates, and operator support | `[INSERT]` |
| Contingency | Only if permitted by the form | `[INSERT]` |
| **Total** |  | **`[INSERT]`** |

## Attachments checklist

Prepare these before opening the form:

- pitch deck or solution overview PDF;
- short product demo or screen recording;
- repository link and deployment instructions;
- screenshots of the working application;
- team biographies and role descriptions;
- CAC certificate and organisation documents, if applicable;
- pilot partner letter or expression of interest, if available;
- 6–12 month implementation plan;
- itemised budget and supplier quotations where available;
- data protection, safeguarding, and consent approach;
- evidence of prototype testing, user interviews, or early traction.

## Final submission check

Before clicking submit:

- Select one primary challenge area.
- Replace every `[INSERT]` and `[CONFIRM]` marker.
- Use evidence-backed numbers for users, traction, and impact.
- Make the pilot location and underserved-community need specific.
- Ensure the team has at least two committed core members, if that requirement remains in the live rules.
- Verify every attachment opens and uses the requested file type and size.
- Save a copy of the completed application and confirmation email.
- Confirm the current deadline in the portal. The public programme page currently displays **December 11, 2026 at 11:59 PM WAT**, but labels the date as a placeholder; treat the live portal and official notice as authoritative.

## Source and project references

- [USPF Changemaker Challenge application portal](https://uspf.innox.africa/apply/universal-service-provision-fund/changemaker/form)
- [Nelsonict AI project README](README.md)
- [Nelsonict AI user guide](docs/USER-GUIDE.md)
- [Nelsonict AI architecture](docs/ARCHITECTURE.md)
