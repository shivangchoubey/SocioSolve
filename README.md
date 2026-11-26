# SocioSolve — Societal Challenge Crowdsourcing & Collaboration Platform

> **Connecting grassroots communities, universities, student innovators, and industry leaders to identify, adopt, and solve real-world societal challenges.**

---

## 1. Project Overview

SocioSolve is a full-stack social-impact innovation platform built with **Django 5**, **SQLite 3**, **Tailwind CSS**, and **GSAP**. Rather than being a generic template or basic CRUD app, SocioSolve implements an authentic **Dark Editorial** aesthetic combined with a rigorous, secure multi-stakeholder architecture.

### Key Capabilities
- **Grassroots Crowdsourcing**: Citizens, NGOs, and local advocates submit documented societal challenges across critical categories (Agriculture, Healthcare, Education, Clean Water, Sustainable Energy, Waste Management, Rural Infrastructure).
- **Administrative Governance**: Multi-tier moderation queue ensuring all incoming challenges are vetted, categorized, and prioritized before publication.
- **University Adoption & Research Squads**: Accredited academic institutions match challenges to relevant departments and form multidisciplinary faculty-student execution teams.
- **Corporate & Industry Sponsorship**: Enterprise partners provide mentorship, technical tooling, and catalytic grant funding.
- **Transparent Accountability**: Open project milestones, field updates, and demonstrable public impact metrics.

---

## 2. Technology Stack & Design System

### 2.1 Core Technologies
- **Backend Framework**: Python 3.12+ / Django 5.1.x
- **Database**: SQLite 3 (`db.sqlite3`), configured with strict relational integrity, indexed queries, and cascade behaviors
- **Frontend & Styling**: Django Template Language (DTL) + Tailwind CSS CLI (custom configured, zero external CDNs)
- **Animation & Interactivity**: GreenSock Animation Platform (GSAP 3.12+) bundled locally via `esbuild`, Vanilla JavaScript
- **Asset Integrity**: 20 locally downloaded and verified high-resolution documentary photographs (no broken external hotlinks)

### 2.2 Design Philosophy: Dark Editorial
SocioSolve uses a bespoke **Dark Editorial** aesthetic inspired by investigative publications and prestigious institutional archives.

#### Approved 5-Colour Palette
| Role | Color Name | Hex Code | Purpose / Usage |
|---|---|---|---|
| **Base Canvas** | Warm Charcoal | `#292824` | Primary background, footer, elevated dark surfaces |
| **Primary Text / Surfaces** | Soft Ivory | `#F1EDE4` | Cards, hero containers, readable surfaces, crisp high-contrast body text |
| **Secondary Accent** | Dark Espresso | `#40372D` | Structural borders, card backgrounds, deep container dividers |
| **Subtle Neutral** | Warm Stone | `#D6CEC0` | Muted borders, tags, secondary metadata badges, subtle dividers |
| **Highlight Accent** | Muted Bronze | `#A88758` | Section subheadings, category badges, interactive hover states, primary buttons |

#### Typography
- **Headings & Editorial Titles**: `DM Serif Display` (editorial serif with refined high-contrast glyphs)
- **Body & Data Displays**: `DM Sans` (clean, highly legible neo-grotesque sans-serif)
- **Metrics & Metadata**: `ui-monospace` / `monospace` (precise technical and status indicators)

---

## 3. Project Architecture & Directory Structure

```
SocioSolve/
│
├── config/                     # Django core project configuration
│   ├── settings.py             # Security, auth, media, static & installed apps
│   ├── urls.py                 # Master URL routing table
│   └── wsgi.py
│
├── accounts/                   # Authentication & custom user management
│   ├── models.py               # CustomUser (email-based login) & UserProfile
│   ├── forms.py                # Registration, login, profile edit forms
│   ├── views.py                # Secure authentication views & profile handler
│   └── urls.py                 # Route definitions for /accounts/
│
├── challenges/                 # Challenge management & editorial moderation
│   ├── models.py               # Category, Challenge, ChallengeAttachment, AdoptionRequest
│   ├── forms.py                # Challenge submission, edit, and administrative review forms
│   ├── validators.py           # Strict MIME, extension & file size validation
│   ├── views.py                # Public discovery, submit, author dashboard, admin review
│   └── urls.py                 # Routes for /challenges/
│
├── universities/               # Academic institutions & departments
│   ├── models.py               # UniversityProfile, Department, UniversityExpertise
│   └── views.py
│
├── collaboration/              # Student/faculty workspaces & milestones
│   ├── models.py               # Project, Team, TeamMembership, Milestone, ProgressUpdate
│   └── views.py
│
├── partnerships/               # Corporate sponsors & technical mentorship
│   ├── models.py               # IndustryProfile, PartnershipRequest, Sponsorship
│   └── views.py
│
├── dashboard/                  # Centralized metrics & stakeholder portal
│   ├── views.py                # Aggregated real-time platform metrics & feeds
│   └── urls.py                 # Routes for /dashboard/
│
├── static/                     # Compiled and static assets
│   ├── css/                    # input.css & compiled output.css
│   ├── js/                     # app.bundle.js (GSAP bundled via esbuild)
│   └── images/                 # 20 curated documentary photographs
│
├── templates/                  # Django HTML templates
│   ├── base.html               # Master layout with navbar, messages & footer
│   ├── home.html               # Dark Editorial landing page
│   ├── accounts/               # Login, registration, profile templates
│   ├── challenges/             # Discovery, detail, submission, author & admin review
│   └── dashboard/              # Centralized analytics dashboard
│
├── docs/                       # Technical specifications & documentation
│   └── database-schema.md      # Complete database schema reference
│
├── tests/                      # Automated test suite
│   ├── test_stage1_landing_page.py
│   ├── test_stage2_models_and_auth.py
│   ├── test_stage2_security.py
│   └── test_stage3_challenge_management.py
│
├── db.sqlite3                  # Persistent SQLite database
├── manage.py
├── package.json                # Tailwind CSS & esbuild toolchain
└── tailwind.config.js          # Bespoke Dark Editorial color palette & typography
```

---

## 4. Database Architecture & Models

The database is built on **SQLite 3** (`db.sqlite3`) and adheres to strict relational database design principles:
- **Custom User Model (`accounts_customuser`)**: Primary login identifier is `email`. Accommodates roles: `CITIZEN`, `NGO`, `UNIVERSITY_ADMIN`, `STUDENT`, `FACULTY`, `INDUSTRY`, `ADMIN`.
- **User Profile (`accounts_userprofile`)**: One-to-one extension containing institutional designation, department, city, state, website, and verification flags.
- **Challenge Taxonomy (`challenges_category`)**: Pre-populated categories with slugs, descriptive summaries, and iconography.
- **Challenge Entity (`challenges_challenge`)**: Core submission model with title, problem description, location, severity priority (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`), expected solution, required skills, supporting image, and lifecycle status.
- **Attachments (`challenges_challengeattachment`)**: Supplemental documents with MIME validation, file size limits, and safe naming.
- **Adoption Requests (`challenges_challengeadoptionrequest`)**: Unique constraint `(challenge, university)` preventing duplicate bids.
- **Collaborative Workspaces (`collaboration_project`)**: One-to-one link to adopted challenges, hosting teams, milestones, and field updates.
- **Partnerships & Grants (`partnerships_sponsorship`)**: Financial and technical sponsorships attached to project workspaces.

For complete column-level definitions, constraints, and indexes, refer to [database-schema.md](file:///e:/SocioSolve/docs/database-schema.md).

---

## 5. Stage 3 — Challenge Management Module

Stage 3 implements the full lifecycle of societal problem submissions, discovery, editorial moderation, and author workspaces.

### 5.1 Challenge Submission
- **Route**: `/challenges/submit/` (`challenges:challenge_submit`)
- **Access**: Authenticated users (`@login_required`).
- **Validation**:
  - Required fields: Title, category, problem description, city, state, priority, expected solution.
  - Image upload: Verified using Pillow (`validate_image_file`). Supported formats: JPEG, PNG, WebP (Max 5 MB).
  - Document upload: Strict extension checking (`validate_document_file`). Rejects executable extensions (`.exe`, `.bat`, `.sh`, `.py`, `.js`, etc.). Max 10 MB.
- **Security & Integrity**:
  - The submitter is always assigned server-side from `request.user` (never accepted from client POST).
  - Initial status is automatically set to `PENDING_REVIEW`.

### 5.2 Challenge Lifecycle & Status State Machine
Challenges traverse the following distinct states:
1. `PENDING_REVIEW` — Default state upon submission. Awaiting administrative moderation. Invisible in public discovery.
2. `APPROVED` — Vetted by an administrator. Visible in public discovery and search listings.
3. `OPEN_FOR_COLLABORATION` — Flagged by an administrator as ready for university adoption bids.
4. `IN_PROGRESS` — Adopted by an accredited university and linked to an active `Project` squad.
5. `COMPLETED` — Challenge resolved with field reports and measurable impact metrics.
6. `REJECTED` — Submissions that do not meet guidelines. Must include an explicit `rejection_reason` logged by the moderator.

### 5.3 Public Discovery & Search Engine
- **Route**: `/challenges/` (`challenges:challenge_list`)
- **Editorial Interface**: High-contrast, responsive card grid with category badges, priority indicators, location tags, and creation dates.
- **Filtering & Search**:
  - Full-text search over `title`, `description`, and `city`/`state` (`Q` expressions).
  - Multi-criteria filters: Category, Priority, and State/City.
  - Sorting: Newest first (`-created_at`), Oldest first (`created_at`).
  - Pagination: 9 challenges per page with preserved querystring navigation.
- **Privacy Enforcement**: The public view strictly filters `Challenge.objects.approved()`. Unapproved challenges cannot be leaked through list views.

### 5.4 Contributor Dashboard ("My Challenges")
- **Route**: `/challenges/my/` (`challenges:my_challenges`)
- **Access**: Authenticated authors.
- **Features**:
  - Summary metrics: Total submitted, pending review, approved, and rejected.
  - Detailed listing with status pill badges.
  - Direct links to **Edit** (`/challenges/<pk>/edit/`) and **Delete** (`/challenges/<pk>/delete/`).
  - Rejection Feedback: Displays the exact administrative reason why a submission was rejected, allowing the author to fix and re-submit (which automatically reverts status to `PENDING_REVIEW`).
  - Workspace Protection: Challenges bound to active `Project` workspaces are locked from unauthorized deletion or mutation.

### 5.5 Administrative Review Queue
- **Routes**:
  - Queue List: `/challenges/admin/review/` (`challenges:admin_challenge_review_list`)
  - Review & Action: `/challenges/admin/review/<pk>/` (`challenges:admin_challenge_review_detail`)
- **Access**: Restricted to `ADMIN` role or `is_staff` accounts via `@role_required(['ADMIN'])`.
- **Review Workflow**:
  - Moderators inspect full problem descriptions, desired outcomes, required skills, and attached files.
  - Actions supported:
    - `APPROVE` — Transition to `APPROVED`.
    - `OPEN_COLLABORATION` — Transition to `OPEN_FOR_COLLABORATION`.
    - `REJECT` — Requires mandatory rejection justification text. Transitions to `REJECTED`.
  - Non-administrative users requesting review routes receive an immediate HTTP 403 Forbidden.

### 5.6 Unified Platform Dashboard
- **Route**: `/dashboard/` (`dashboard:home`)
- **Features**:
  - Live metric counters derived from real SQLite records: Total Challenges, In Review, Approved, Open for Adoption, and Completed.
  - Role-contextual greeting and institutional profile indicator.
  - Recent Submissions table and Live Platform Activity stream.

---

## 6. Stage 4 — University Portal & Rule-Based Challenge Matching Engine

Stage 4 establishes the academic integration layer, enabling universities to manage their institutional faculties, technical domain capabilities, discover dynamically scored societal problems, and submit formal adoption proposals.

### 6.1 University Profile & Accreditation Management
- **Routes**:
  - Public Directory: `/universities/` (`universities:directory`)
  - Detail Profile: `/universities/<slug>/` (`universities:detail`)
  - Portal & Dashboard: `/universities/portal/` (`universities:dashboard`)
  - Profile Creation & Editing: `/universities/portal/create/` and `/universities/portal/edit/`
- **Security & Authorization**:
  - Only assigned university administrators (`user == university.user`) or platform admins may edit institutional profiles.
  - Verification flag (`verification_status`) is strictly excluded from client forms and cannot be self-assigned.

### 6.2 Department & Expertise Management (CRUD)
- **Academic Departments** (`/universities/portal/departments/`):
  - Institutional faculties (e.g. Mechanical, Agricultural, Civil Engineering, Biotechnology).
  - Uniqueness constraint enforced per university (`unique_together = ['university', 'name']`).
- **Domain Capabilities & Expertise** (`/universities/portal/expertise/`):
  - Specialized research areas (e.g. Solar Cold Storage, Water Desalination, Arsenic Adsorption).
  - Relationally linked to `UniversityProfile` and optional `Department`.
  - Enforces ownership and unique constraint per university.

### 6.3 Rule-Based Matching Engine (`universities.services.matching`)
- **Deterministic 100-Point Scoring Model**:
  $$\text{Score} = \min(100, S_{\text{category}} + S_{\text{dept}} + S_{\text{expertise}} + S_{\text{skills}})$$
  - **Category Alignment (40 Points)**: Evaluates semantic overlap between the challenge category keywords and institutional departments/expertise.
  - **Department Match (30 Points)**: Matches challenge title, problem description, and required skills with departmental faculties.
  - **Expertise Match (20 Points)**: Compares specific `UniversityExpertise` records (`area_name`, `description`) with problem requirements.
  - **Required Skills Match (10 Points)**: Evaluates coverage ratio across all requested technical competencies.
- **Explainability**: Every calculation yields itemized point breakdowns, matched entities, and missing requirement alerts.
- **Normalization**: Text is sanitized through lowercasing, punctuation stripping, stopword filtering, and academic domain stemming.
- **Integrity**: Institutions with missing departments or expertise receive an authentic 0 score (no artificial inflation).

### 6.4 University Challenge Discovery & Matching
- **Route**: `/universities/challenges/` (`universities:challenge_discovery`)
- **Features**:
  - Live rule-based match scores calculated on the fly for the authenticated university.
  - Color-coded alignment score pills (e.g., `85% Match`, `40/40 Category`, etc.).
  - Multi-criteria filtering by category, priority, and location, with sorting by highest match score (`sort=match`).

### 6.5 Challenge Adoption Workflow & Platform Admin Review
- **Adoption Request Submission** (`/universities/challenges/<slug>/adopt/`):
  - Restricted to verified institutions (`verification_status == VERIFIED`).
  - Restricted to eligible challenge statuses (`APPROVED` or `OPEN_FOR_COLLABORATION`).
  - Submits detailed proposal, estimated duration, proposed lead departments, and equipment notes into `ChallengeAdoptionRequest`.
  - Duplicate bids for the same challenge by the same institution are prevented by database constraints.
- **Platform Administrator Review Station** (`/universities/admin/adoptions/`):
  - Platform administrators inspect adoption proposals, review algorithmic match breakdowns, and determine acceptance (`APPROVED`) or rejection (`REJECTED` with mandatory review notes).
  - Approving an adoption automatically transitions the challenge to `OPEN_FOR_COLLABORATION` (or active squad pipeline).
- **Institutional Accreditation Queue** (`/universities/admin/verifications/`):
  - Platform administrators evaluate and formally grant `VERIFIED` accreditation to legitimate institutions.

---

## 7. Security & Data Protection Implementations

1. **Role-Based Server-Side Authorization**:
   - Implemented via `@role_required` and custom decorators.
   - Public self-registration as `ADMIN` is strictly rejected by `UserRegistrationForm`.
   - Users cannot escalate roles through profile editing (`user.save(update_fields=...)`).
   - University administration routes are strictly guarded by `can_manage_university()`.
2. **Object-Level Permission Guards**:
   - Authors can only view, edit, or delete challenges they own.
   - Non-administrators and non-owners attempting to access unapproved challenges receive HTTP 403.
   - Universities can only manage their own departments and expertise domains.
3. **Open Redirect Sanitization**:
   - `login_view` validates all `?next=` parameters using `url_has_allowed_host_and_scheme(url=redirect_to, allowed_hosts={request.get_host()})`.
4. **File Upload Security**:
   - Pillow-backed binary header validation for images.
   - Blacklist prevention against executable binaries and script files.
   - Uploads isolated in `media/challenges/`.
   - Safe sanitized filenames generated via `generate_safe_filename()`.
5. **CSRF & Password Hashing**:
   - Standard Django CSRF tokens on all POST forms.
   - PBKDF2 with SHA-256 password hashing.

---

## 8. Running the Project Locally

### 8.1 Prerequisites
- Python 3.12+
- Node.js 18+ & npm (for Tailwind and esbuild asset compilation)

### 8.2 Setup Instructions

1. **Activate Python Virtual Environment**:
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

2. **Verify Database Migrations**:
   ```powershell
   python manage.py migrate
   ```

3. **Compile Frontend Assets** (Tailwind CSS & GSAP bundle):
   ```powershell
   npm run build
   ```

4. **Start the Development Server**:
   ```powershell
   python manage.py runserver 127.0.0.1:8000
   ```

5. **Access the Application**:
   - Public Landing Page: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
   - Challenge Discovery: [http://127.0.0.1:8000/challenges/](http://127.0.0.1:8000/challenges/)
   - Challenge Submission: [http://127.0.0.1:8000/challenges/submit/](http://127.0.0.1:8000/challenges/submit/)
   - University Directory: [http://127.0.0.1:8000/universities/](http://127.0.0.1:8000/universities/)
   - University Portal & Dashboard: [http://127.0.0.1:8000/universities/portal/](http://127.0.0.1:8000/universities/portal/)
   - University Challenge Matching: [http://127.0.0.1:8000/universities/challenges/](http://127.0.0.1:8000/universities/challenges/)
   - Platform Dashboard: [http://127.0.0.1:8000/dashboard/](http://127.0.0.1:8000/dashboard/)
   - Django Admin: [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

---

## 9. Verification & Automated Test Suite

SocioSolve includes an automated test suite comprising **50 comprehensive unit and integration tests** testing all layers of the application.

### Running Tests
```powershell
python manage.py test tests
```

### Test Coverage Breakdown
- `test_stage1_landing_page.py` (4 tests):
  - Landing page HTTP 200 response and template rendering.
  - Image assets verification (20 local photographs verified on disk).
  - CSS/JS asset bundle integrity.
  - Editorial copy and typography rendering.
- `test_stage2_models_and_auth.py` (11 tests):
  - CustomUser registration and authentication via email.
  - UserProfile auto-creation signals.
  - Relational models (Categories, Challenges, University Profiles, Departments, Projects, Teams, Sponsorships).
  - Unique constraints (prevention of duplicate adoptions and duplicate team memberships).
- `test_stage2_security.py` (9 tests):
  - Prevention of self-registration as ADMIN.
  - Role tampering protection during profile updates.
  - Open redirect attack mitigation in login redirects.
  - Unauthorized workspace and admin page access rejection (HTTP 403).
  - Unverified university adoption blocking.
  - Object-level challenge editing protection.
- `test_stage3_challenge_management.py` (14 tests):
  - Challenge submission workflow (auto `PENDING_REVIEW`, submitter assignment).
  - Public visibility rules (unapproved challenges hidden from public discovery).
  - Detail page authorization (HTTP 403 for unauthorized users viewing unapproved challenges).
  - Multi-criteria search, category filtering, priority filtering, and pagination.
  - Contributor workspace ("My Challenges") status listings and metrics.
  - Challenge edit permissions and automatic re-submission to `PENDING_REVIEW`.
  - Challenge deletion and active project locking.
  - Administrative review approval and collaborate workflows.
  - Administrative rejection with mandatory justification.
  - File upload validator checks (extension, size, and binary type).
  - Safe filename generation and path-traversal prevention.
  - Status transition state machine enforcement.
  - Complete dashboard status metrics breakdown.
  - Dashboard feed privacy protection.
- `test_stage4_university_portal.py` (12 tests):
  - University directory public discovery, search by location, and verification filters.
  - University detail station rendering departments and domain expertise.
  - Profile modification permissions and self-verification prevention.
  - Platform administrator accreditation verification queue and action workflow.
  - Department CRUD operations and duplicate name prevention.
  - Domain expertise CRUD operations and duplicate area prevention.
  - Rule-based matching engine score calculations (40/30/20/10 points breakdown).
  - Missing academic data 0-score defense.
  - Ranking ordering for universities and challenges.
  - University challenge discovery view and sort by match score.
  - Challenge adoption proposal submission, unverified block, and duplicate rejection.
  - Platform administrator adoption review, approval, and rejection workflow.
  - University dashboard metrics and dynamic recommendations.

---

## 10. Next Milestone — Stage 5
**Stage 5: Student & Faculty Collaboration Workspaces**
- Project squad creation and multi-disciplinary team formation.
- Faculty mentor assignment and student role allocation.
- Milestone tracking and field progress reporting.
- Public project showcase and community feedback integration.
