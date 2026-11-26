# SocioSolve — Database Architecture & Schema Specification

This document provides the complete database schema for the **SocioSolve** platform, including all Django models, relationships, field constraints, exact generated SQLite table names, foreign keys, and instructions for database inspection using **DB Browser for SQLite**.

---

## 1. Database Overview

- **Engine**: SQLite 3 (`django.db.backends.sqlite3`)
- **Database File**: `db.sqlite3` located at the project root (`e:\SocioSolve\db.sqlite3`)
- **Total Relational Tables**: 17 application-specific tables (+ Django core tables)
- **Primary Keys**: Auto-incrementing 64-bit integer (`BigAutoField`)

---

## 2. Table-by-Table Relational Schema

### 2.1 Accounts Module

#### 1. `accounts_customuser`
Custom user model using `email` as the unique authentication identifier.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique user identifier |
| `password` | VARCHAR(128) | NOT NULL | PBKDF2/SHA-256 hashed password |
| `last_login` | DATETIME | NULLABLE | Timestamp of last authentication |
| `is_superuser` | BOOLEAN | DEFAULT 0 | Django superuser administrative access |
| `first_name` | VARCHAR(150) | BLANK | Standard user first name |
| `last_name` | VARCHAR(150) | BLANK | Standard user last name |
| `is_staff` | BOOLEAN | DEFAULT 0 | Grants Django admin dashboard access |
| `is_active` | BOOLEAN | DEFAULT 1 | User account activation status |
| `date_joined` | DATETIME | NOT NULL | Account creation timestamp |
| `username` | VARCHAR(150) | UNIQUE, NULLABLE | Optional unique username slug |
| `email` | VARCHAR(254) | UNIQUE, NOT NULL | Primary login identifier |
| `full_name` | VARCHAR(255) | NOT NULL | User's full display name |
| `phone_number` | VARCHAR(20) | NULLABLE | Contact telephone |
| `role` | VARCHAR(30) | DEFAULT 'CITIZEN' | CITIZEN, NGO, UNIVERSITY_ADMIN, STUDENT, FACULTY, INDUSTRY, ADMIN |
| `organization_name` | VARCHAR(255) | NULLABLE | Institution or corporate entity name |
| `avatar` | VARCHAR(100) | NULLABLE | Path to user profile photo |
| `bio` | TEXT | NULLABLE | Personal summary / mission statement |
| `created_at` | DATETIME | NOT NULL | Record creation timestamp |
| `updated_at` | DATETIME | NOT NULL | Last update timestamp |

#### 2. `accounts_userprofile`
Extended institutional profile automatically synchronized with `accounts_customuser` via signals.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique profile identifier |
| `user_id` | INTEGER | UNIQUE, FOREIGN KEY (`accounts_customuser.id`) ON DELETE CASCADE | Associated user account |
| `designation` | VARCHAR(150) | BLANK | Professional title (e.g. Lead Researcher) |
| `department_or_field`| VARCHAR(150) | BLANK | Department or academic discipline |
| `city` | VARCHAR(100) | BLANK | City of operation |
| `state` | VARCHAR(100) | BLANK | State / Province |
| `website_or_linkedin`| VARCHAR(300) | BLANK | External reference URL |
| `expertise_tags` | VARCHAR(255) | BLANK | Comma-separated domain competencies |
| `is_verified` | BOOLEAN | DEFAULT 0 | Institutional credential verification flag |
| `created_at` | DATETIME | NOT NULL | Timestamp |
| `updated_at` | DATETIME | NOT NULL | Timestamp |

---

### 2.2 Challenges Module

#### 3. `challenges_category`
Taxonomy of societal challenges.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Category ID |
| `name` | VARCHAR(100) | UNIQUE, NOT NULL | Category name (e.g. Agriculture, Water) |
| `slug` | VARCHAR(120) | UNIQUE, NOT NULL | URL-safe slug |
| `description` | TEXT | BLANK | Category overview |
| `icon_name` | VARCHAR(50) | BLANK | UI icon identifier |
| `created_at` | DATETIME | NOT NULL | Timestamp |
| `updated_at` | DATETIME | NOT NULL | Timestamp |

#### 4. `challenges_challenge`
Grassroots societal problems submitted by citizens and NGOs.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Challenge ID |
| `title` | VARCHAR(255) | NOT NULL | Challenge headline |
| `slug` | VARCHAR(280) | UNIQUE, NOT NULL | Unique URL slug |
| `description` | TEXT | NOT NULL | Detailed background & pain point |
| `category_id` | INTEGER | FOREIGN KEY (`challenges_category.id`) ON DELETE PROTECT | Domain category |
| `submitter_id` | INTEGER | FOREIGN KEY (`accounts_customuser.id`) ON DELETE CASCADE | Submitting citizen or NGO |
| `location` | VARCHAR(255) | NOT NULL | Geographical location |
| `priority` | VARCHAR(20) | DEFAULT 'MEDIUM' | LOW, MEDIUM, HIGH, CRITICAL |
| `status` | VARCHAR(30) | DEFAULT 'PENDING_REVIEW' | PENDING_REVIEW, APPROVED, OPEN_FOR_COLLABORATION, IN_PROGRESS, COMPLETED, REJECTED |
| `expected_solution`| TEXT | BLANK | Desired technological outcome |
| `required_skills` | VARCHAR(255) | BLANK | Keywords for recommendation engine |
| `image` | VARCHAR(100) | NULLABLE | Documentary photograph path |
| `is_featured` | BOOLEAN | DEFAULT 0 | Highlights challenge on public page |
| `created_at` | DATETIME | NOT NULL | Submission timestamp |
| `updated_at` | DATETIME | NOT NULL | Last modification timestamp |

*Indexes*: `(status, priority)`, `(category_id, status)`, `created_at`.

#### 5. `challenges_challengeattachment`
Supporting documentation, lab reports, or site surveys.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Attachment ID |
| `challenge_id` | INTEGER | FOREIGN KEY (`challenges_challenge.id`) ON DELETE CASCADE | Parent challenge |
| `file` | VARCHAR(100) | NOT NULL | Uploaded document path |
| `title` | VARCHAR(255) | BLANK | Descriptive title |
| `file_type` | VARCHAR(50) | BLANK | MIME or file extension |
| `uploaded_at` | DATETIME | NOT NULL | Upload timestamp |

#### 6. `challenges_challengeadoptionrequest`
Formal requests submitted by universities to adopt a challenge for laboratory development.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Request ID |
| `challenge_id` | INTEGER | FOREIGN KEY (`challenges_challenge.id`) ON DELETE CASCADE | Target challenge |
| `university_id` | INTEGER | FOREIGN KEY (`universities_universityprofile.id`) ON DELETE CASCADE | Applying university |
| `submitted_by_id` | INTEGER | FOREIGN KEY (`accounts_customuser.id`) ON DELETE CASCADE | Submitting faculty/admin |
| `proposal` | TEXT | NOT NULL | Research plan & student squad scope |
| `estimated_duration_months`| INTEGER | DEFAULT 6 | Timeline in months |
| `status` | VARCHAR(20) | DEFAULT 'PENDING' | PENDING, APPROVED, REJECTED, WITHDRAWN |
| `reviewed_by_id` | INTEGER | NULLABLE, FOREIGN KEY (`accounts_customuser.id`) ON DELETE SET NULL | Reviewing administrator |
| `review_notes` | TEXT | BLANK | Administrative remarks |
| `created_at` | DATETIME | NOT NULL | Submission timestamp |
| `updated_at` | DATETIME | NOT NULL | Review timestamp |

*Constraints*: `UNIQUE(challenge_id, university_id)` (prevents duplicate adoption requests from the same university).

---

### 2.3 Universities Module

#### 7. `universities_universityprofile`
Accredited universities and higher education institutions.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | University ID |
| `user_id` | INTEGER | NULLABLE, UNIQUE, FOREIGN KEY (`accounts_customuser.id`) ON DELETE CASCADE | Designated university admin |
| `name` | VARCHAR(255) | UNIQUE, NOT NULL | Official institution name |
| `slug` | VARCHAR(280) | UNIQUE, NOT NULL | URL-safe slug |
| `code` | VARCHAR(50) | BLANK | Acronym (e.g. IITB, COEP) |
| `description` | TEXT | NOT NULL | Research scope & facilities |
| `location` | VARCHAR(255) | NOT NULL | Campus city & state |
| `website` | VARCHAR(300) | BLANK | Official website |
| `contact_email` | VARCHAR(254) | NOT NULL | Primary contact inbox |
| `logo` | VARCHAR(100) | NULLABLE | Institutional crest / emblem |
| `verification_status`| VARCHAR(20) | DEFAULT 'PENDING' | PENDING, VERIFIED, REJECTED |
| `created_at` | DATETIME | NOT NULL | Onboarding timestamp |
| `updated_at` | DATETIME | NOT NULL | Profile update timestamp |

#### 8. `universities_department`
Academic departments within each university.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Department ID |
| `university_id` | INTEGER | FOREIGN KEY (`universities_universityprofile.id`) ON DELETE CASCADE | Parent university |
| `name` | VARCHAR(255) | NOT NULL | Department name |
| `head_of_department`| VARCHAR(255) | BLANK | HOD / Dean name |
| `contact_email` | VARCHAR(254) | BLANK | Department contact inbox |
| `created_at` | DATETIME | NOT NULL | Timestamp |
| `updated_at` | DATETIME | NOT NULL | Timestamp |

*Constraints*: `UNIQUE(university_id, name)` (prevents duplicate departments per university).

#### 9. `universities_universityexpertise`
Technical competencies used by the rule-based recommendation engine.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Expertise ID |
| `university_id` | INTEGER | FOREIGN KEY (`universities_universityprofile.id`) ON DELETE CASCADE | Parent university |
| `department_id` | INTEGER | NULLABLE, FOREIGN KEY (`universities_department.id`) ON DELETE SET NULL | Specialized department |
| `area_name` | VARCHAR(255) | NOT NULL | Domain competence |
| `description` | TEXT | BLANK | Research notes & publications |
| `created_at` | DATETIME | NOT NULL | Timestamp |

*Constraints*: `UNIQUE(university_id, area_name)`.

---

### 2.4 Collaboration Workspace Module

#### 10. `collaboration_project`
Approved collaborative workspaces tackling an adopted challenge.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Project ID |
| `challenge_id` | INTEGER | UNIQUE, FOREIGN KEY (`challenges_challenge.id`) ON DELETE PROTECT | Adopted challenge |
| `university_id` | INTEGER | FOREIGN KEY (`universities_universityprofile.id`) ON DELETE PROTECT | Lead university |
| `title` | VARCHAR(255) | NOT NULL | Project title |
| `slug` | VARCHAR(280) | UNIQUE, NOT NULL | URL-safe slug |
| `description` | TEXT | NOT NULL | Technical specification |
| `faculty_mentor_id`| INTEGER | NULLABLE, FOREIGN KEY (`accounts_customuser.id`) ON DELETE SET NULL | Faculty principal investigator |
| `start_date` | DATE | NOT NULL | Inception date |
| `expected_completion_date`| DATE | NULLABLE | Projected milestone date |
| `actual_completion_date`| DATE | NULLABLE | Conclusion date |
| `status` | VARCHAR(20) | DEFAULT 'PLANNING' | PLANNING, ACTIVE, IN_REVIEW, COMPLETED, ON_HOLD |
| `progress_percentage`| INTEGER | DEFAULT 0 | 0 to 100 percentage |
| `outcome_summary` | TEXT | BLANK | Field outcome & social dividend |
| `featured_image` | VARCHAR(100) | NULLABLE | Prototype photograph |
| `created_at` | DATETIME | NOT NULL | Timestamp |
| `updated_at` | DATETIME | NOT NULL | Timestamp |

#### 11. `collaboration_team`
Student engineering and research squad assigned to the project.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Team ID |
| `project_id` | INTEGER | UNIQUE, FOREIGN KEY (`collaboration_project.id`) ON DELETE CASCADE | Associated project |
| `name` | VARCHAR(255) | NOT NULL | Team moniker (e.g. Agritech Squad Alpha) |
| `leader_id` | INTEGER | NULLABLE, FOREIGN KEY (`accounts_customuser.id`) ON DELETE SET NULL | Student team lead |
| `created_at` | DATETIME | NOT NULL | Timestamp |
| `updated_at` | DATETIME | NOT NULL | Timestamp |

#### 12. `collaboration_teammembership`
Individual student/researcher memberships in project squads.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Membership ID |
| `team_id` | INTEGER | FOREIGN KEY (`collaboration_team.id`) ON DELETE CASCADE | Assigned squad |
| `user_id` | INTEGER | FOREIGN KEY (`accounts_customuser.id`) ON DELETE CASCADE | Student or faculty member |
| `role_in_team` | VARCHAR(120) | DEFAULT 'Researcher / Developer' | Role (e.g. Firmware Engineer) |
| `is_leader` | BOOLEAN | DEFAULT 0 | Squad leadership flag |
| `status` | VARCHAR(20) | DEFAULT 'ACTIVE' | ACTIVE, PENDING, REMOVED |
| `joined_at` | DATETIME | NOT NULL | Enrolment timestamp |

*Constraints*: `UNIQUE(team_id, user_id)` (prevents duplicate membership in the same squad).

#### 13. `collaboration_milestone`
Six sequential stages of project development.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Milestone ID |
| `project_id` | INTEGER | FOREIGN KEY (`collaboration_project.id`) ON DELETE CASCADE | Parent project |
| `title` | VARCHAR(255) | NOT NULL | Milestone title |
| `stage_order` | INTEGER | DEFAULT 1 | Sequential order (1 to 6) |
| `description` | TEXT | BLANK | Stage deliverables |
| `target_date` | DATE | NULLABLE | Target completion date |
| `is_completed` | BOOLEAN | DEFAULT 0 | Verification status |
| `completed_at` | DATETIME | NULLABLE | Sign-off timestamp |
| `created_at` | DATETIME | NOT NULL | Timestamp |
| `updated_at` | DATETIME | NOT NULL | Timestamp |

#### 14. `collaboration_progressupdate`
Chronological progress updates logged by authorized squad members.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Update ID |
| `project_id` | INTEGER | FOREIGN KEY (`collaboration_project.id`) ON DELETE CASCADE | Associated project |
| `author_id` | INTEGER | FOREIGN KEY (`accounts_customuser.id`) ON DELETE CASCADE | Authoring member |
| `title` | VARCHAR(255) | NOT NULL | Update headline |
| `description` | TEXT | NOT NULL | Engineering findings |
| `progress_percentage`| INTEGER | NOT NULL | Updated completion percentage |
| `attachment` | VARCHAR(100) | NULLABLE | Telemetry data or test log |
| `created_at` | DATETIME | NOT NULL | Timestamp |

---

### 2.5 Industry Partnerships Module

#### 15. `partnerships_industryprofile`
Corporate R&D departments, industrial manufacturers, and CSR foundations.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Industry ID |
| `user_id` | INTEGER | NULLABLE, UNIQUE, FOREIGN KEY (`accounts_customuser.id`) ON DELETE CASCADE | Corporate representative |
| `company_name` | VARCHAR(255) | UNIQUE, NOT NULL | Enterprise name |
| `slug` | VARCHAR(280) | UNIQUE, NOT NULL | URL-safe slug |
| `description` | TEXT | NOT NULL | Corporate overview & CSR mission |
| `industry_sector`| VARCHAR(150) | NOT NULL | Sector (e.g. Agritech, MedTech) |
| `location` | VARCHAR(255) | NOT NULL | Headquarters city & state |
| `website` | VARCHAR(300) | BLANK | Corporate URL |
| `contact_email` | VARCHAR(254) | NOT NULL | Official liaison email |
| `expertise` | TEXT | BLANK | Engineering mentorship domains |
| `company_logo` | VARCHAR(100) | NULLABLE | Corporate brandmark |
| `verification_status`| VARCHAR(20) | DEFAULT 'PENDING' | PENDING, VERIFIED, REJECTED |
| `created_at` | DATETIME | NOT NULL | Timestamp |
| `updated_at` | DATETIME | NOT NULL | Timestamp |

#### 16. `partnerships_partnershiprequest`
Expressions of interest from enterprises to mentor or sponsor challenges/projects.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Request ID |
| `industry_id` | INTEGER | FOREIGN KEY (`partnerships_industryprofile.id`) ON DELETE CASCADE | Sponsoring company |
| `challenge_id` | INTEGER | NULLABLE, FOREIGN KEY (`challenges_challenge.id`) ON DELETE CASCADE | Target challenge |
| `project_id` | INTEGER | NULLABLE, FOREIGN KEY (`collaboration_project.id`) ON DELETE CASCADE | Target project |
| `partnership_type`| VARCHAR(30) | DEFAULT 'MENTORSHIP' | MENTORSHIP, SPONSORSHIP, TECHNICAL_RESOURCES, JOINT_R_AND_D |
| `proposed_contribution`| TEXT | NOT NULL | Specific commitment scope |
| `status` | VARCHAR(20) | DEFAULT 'PENDING' | PENDING, ACCEPTED, REJECTED, COMPLETED |
| `reviewed_by_id`| INTEGER | NULLABLE, FOREIGN KEY (`accounts_customuser.id`) ON DELETE SET NULL | Reviewing administrator |
| `response_notes`| TEXT | BLANK | Administrative remarks |
| `created_at` | DATETIME | NOT NULL | Submission timestamp |
| `updated_at` | DATETIME | NOT NULL | Review timestamp |

#### 17. `partnerships_sponsorship`
Formal financial grants or physical equipment allocations committed to a project.

| Column Name | SQLite Type | Constraints & Default | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Sponsorship ID |
| `industry_id` | INTEGER | FOREIGN KEY (`partnerships_industryprofile.id`) ON DELETE CASCADE | Sponsoring enterprise |
| `project_id` | INTEGER | FOREIGN KEY (`collaboration_project.id`) ON DELETE CASCADE | Beneficiary project |
| `partnership_request_id`| INTEGER | NULLABLE, FOREIGN KEY (`partnerships_partnershiprequest.id`) ON DELETE SET NULL | Originating request |
| `title` | VARCHAR(255) | NOT NULL | Grant title |
| `amount_committed`| DECIMAL(12, 2) | DEFAULT 0.00 | Financial commitment in INR |
| `currency` | VARCHAR(10) | DEFAULT 'INR' | Currency code |
| `contribution_details`| TEXT | NOT NULL | Disbursement schedule |
| `status` | VARCHAR(20) | DEFAULT 'PROPOSED' | PROPOSED, COMMITTED, DISBURSED |
| `created_at` | DATETIME | NOT NULL | Timestamp |
| `updated_at` | DATETIME | NOT NULL | Timestamp |

---

## 3. SQLite Database Inspection Using DB Browser

### 3.1 Opening the Database
1. Launch **DB Browser for SQLite** (download from [https://sqlitebrowser.org/](https://sqlitebrowser.org/)).
2. Click **Open Database** (`Ctrl + O`).
3. Select `db.sqlite3` located in `e:\SocioSolve\db.sqlite3`.
4. Switch to the **Database Structure** tab to observe all 17 tables, indexes, and schema definitions.

### 3.2 Browsing Data
- Select the **Browse Data** tab.
- In the **Table** dropdown, choose any table (e.g. `challenges_challenge`, `accounts_customuser`, `collaboration_project`).
- Use the quick filter bar at the top of each column to filter records by status, category, or role.

### 3.3 Executing SQL Queries
Switch to the **Execute SQL** tab (`F5` to execute):

```sql
-- 1. View all approved challenges with their category and submitter
SELECT 
    c.id, 
    c.title, 
    cat.name AS category, 
    u.full_name AS submitter, 
    c.priority, 
    c.status
FROM challenges_challenge c
JOIN challenges_category cat ON c.category_id = cat.id
JOIN accounts_customuser u ON c.submitter_id = u.id
ORDER BY c.created_at DESC;

-- 2. Inspect active university projects and assigned faculty mentors
SELECT 
    p.id, 
    p.title AS project_title, 
    uni.name AS university_name, 
    m.full_name AS mentor_name, 
    p.progress_percentage, 
    p.status
FROM collaboration_project p
JOIN universities_universityprofile uni ON p.university_id = uni.id
LEFT JOIN accounts_customuser m ON p.faculty_mentor_id = m.id;

-- 3. Review total sponsorship commitments by industry partners
SELECT 
    ind.company_name, 
    s.title AS grant_title, 
    s.currency, 
    s.amount_committed, 
    s.status
FROM partnerships_sponsorship s
JOIN partnerships_industryprofile ind ON s.industry_id = ind.id;
```

---

## 4. Integrity and Concurrency Notice
- Direct SQL `INSERT`/`UPDATE` modifications executed within DB Browser must strictly obey foreign key relationships and unique constraints.
- Always close DB Browser or write transactions before running Django management commands to prevent SQLite database lock collisions (`database is locked`).
