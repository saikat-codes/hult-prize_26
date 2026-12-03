# Hult Prize NIT Durgapur — Project & Operations Manual

This manual explains everything about the **Hult Prize NIT Durgapur** web platform: its architecture, how to set it up and run it locally or in production, how administrators operate it, and how every feature works under the hood.

---

## 1. Project Overview

This is a **Django 6.0** web application built for the **Entrepreneurship Development Cell (EDC), NIT Durgapur** to manage the on-campus **Hult Prize** competition.

### Core Capabilities
- **Student Registration & Authentication**: Sign up restricted to `@nitdgp.ac.in` emails, email verification via token, login/logout, and password reset.
- **Team Management (up to 4 members: 1 Leader + 3 Members)**:
  - Leaders can create a team and send email invitations to up to 3 teammates.
  - Non-leaders can browse teams and send join requests (rate-limited to 1 request per 24 hours).
  - Leaders can accept join requests via email link.
- **Information Pages**: Competition home page, FAQs/timeline (`/faqs`), and Winners & Speakers showcase (`/speakers`).
- **Admin Operations**: Toggle registrations open/closed, manage FAQs and Speakers, monitor teams, and export participant/team data to CSV (`/teamsCSV`).
- **Quiz Module (`quiz` app)**: Built-in timed quiz and leaderboard system (currently **disabled** in URL routing and navbar; can be re-enabled when needed).

### Technology Stack
- **Backend**: Python 3.12+, Django 6.0
- **Database**: SQLite (`db.sqlite3` by default)
- **Static Files**: WhiteNoise (`whitenoise.runserver_nostatic` + `WhiteNoiseMiddleware`)
- **Environment Config**: `django-environ` (`.env` file) + `os.environ`
- **Rich Text**: `django-ckeditor` (in `requirements.txt`)
- **Email**: Django SMTP backend (configured for Gmail by default)
- **Frontend**: Django Templates (HTML5), CSS3, Vanilla JS, Font Awesome & Google Fonts (via CDN)

---

## 2. Project Structure

```text
hult-prize-website/
├── manage.py                  # Django CLI entry point
├── requirements.txt           # Python dependencies
├── README.md                  # Repository overview
├── manual.md                  # This manual
├── .gitignore                 # Ignores venv/, db.sqlite3, .env, migrations/, media/, staticfiles/
├── hultprize/                 # Project configuration package
│   ├── settings.py            # Django settings, DB, static/media, email config
│   ├── urls.py                # Root URL router
│   ├── wsgi.py                # WSGI entry point
│   └── asgi.py                # ASGI entry point
├── teams/                     # Main application (auth, teams, FAQs, speakers, CSV)
│   ├── models.py              # RegistrationsOpen, Team, TeamMember, UnverifiedTeamMember, Faq, Speaker, SpeakersFaq
│   ├── views.py               # All core views and email logic
│   ├── urls.py                # App URL routes
│   ├── admin.py               # Registers all teams models in Django Admin
│   ├── templates/             # HTML templates (plus backupFiles2025/ archive)
│   └── static/                # CSS, JS, images (assets/), and video/background.mp4
└── quiz/                      # Timed quiz & leaderboard app (currently disabled in URLs)
    ├── models.py              # Category, Question, Choice, UserResponse, Leaderboard
    ├── views.py               # Quiz flow, timer logic, point calculation, leaderboard
    ├── urls.py                # Quiz URL routes
    ├── admin.py               # Admin registration with inline Choice editor
    └── templates/quiz/        # Quiz HTML templates
```

> **Note:** `migrations/` directories are listed in `.gitignore`, so migration files are not committed to Git. You must run `makemigrations` before `migrate` on a fresh setup.

---

## 3. Setup & Running Locally

### Step 1: Create and Activate a Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Configure Environment Variables
Create a `.env` file in the project root (`/home/saikat/Projects/hult-prize-website/.env`):

```env
SECRET_KEY=your-django-secret-key
EMAIL_HOST=smtp.gmail.com
EMAIL_USE_TLS=True
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-gmail-app-password
```

> **Important Gotcha in `hultprize/settings.py`:**
> 1. `SECRET_KEY = os.environ.get('SECRET_KEY')` is evaluated at **line 26**, *before* `env.read_env(str(BASE_DIR / '.env'))` is called at **line 152**. Because of this, `SECRET_KEY` will be `None` unless you also export it in your shell before running `manage.py`:
>    ```bash
>    export SECRET_KEY="your-django-secret-key"
>    ```
> 2. `DEBUG = False` is hardcoded at **line 29** of `hultprize/settings.py`. If you are developing locally and want detailed error pages, temporarily set `DEBUG = True` (never commit `DEBUG = True` to production).

For Gmail SMTP, enable 2-Step Verification on the Google account and generate a 16-character **App Password** for `EMAIL_HOST_PASSWORD`.

### Step 4: Initialize the Database
Because `migrations/` is gitignored, generate migrations for both apps first:
```bash
python manage.py makemigrations teams quiz
python manage.py migrate
```

### Step 5: Create an Admin (Superuser) Account
```bash
python manage.py createsuperuser
```

### Step 6: Collect Static Files
Since `DEBUG = False` and `whitenoise.runserver_nostatic` is enabled, static files must be collected into `staticfiles/` for CSS, JS, and images to load:
```bash
python manage.py collectstatic --noinput
```

### Step 7: Start the Development Server
```bash
python manage.py runserver
```
Visit `http://127.0.0.1:8000/` for the site and `http://127.0.0.1:8000/admin/` for the admin panel.

---

## 4. Operator & Admin Guide

Log in to `/admin/` using your superuser credentials.

### 4.1 Opening and Closing Registrations
- Go to **Teams → Registrations opens** (`/admin/teams/registrationsopen/`).
- Create **one** record (or edit the existing one) and set **`is_open`**:
  - `True`: Users can sign up (`/signup`), create teams (`/create-team`), and send join requests (`/join-team`).
  - `False` (or no record exists): Registration actions are blocked and users see *"Registration is now closed"*.
- `is_registration_open()` checks `RegistrationsOpen.objects.first()`, so keep only a single record in this table.

### 4.2 Managing FAQs and Speakers
- **FAQs**: Add/edit records under **Teams → Faqs**. Displayed on `/faqs`.
- **Speakers & Winners**: Add/edit records under **Teams → Speakers** (`name`, `about`, `photo` uploaded to `media/speakers/`, and `year`). Displayed on `/speakers`, grouped/ordered by `year` descending.
- **Speaker FAQs**: Add Q&As linked to a specific speaker under **Teams → Speakers faqs**.

### 4.3 Monitoring Teams & Exporting CSV
- View all registered user profiles under **Teams → Teams**, accepted members under **Teams → Team members**, and pending invites under **Teams → Unverified team members**.
- **Exporting CSV**: While logged in as a **staff** or **superuser** account, visit:
  ```text
  /teamsCSV
  ```
  This downloads `teams.csv` containing:
  1. **Formed Teams**: Team Name, Member Name (with `(Leader)` tag for the leader), Email, and Phone No.
  2. **Registered but not part of a team**: Users who have registered but have neither created a team with members nor joined another team.

### 4.4 Operating the Quiz Module (Currently Disabled)
The `quiz` app is included in `INSTALLED_APPS` but its routes and navbar link are commented out.

**To enable the Quiz module:**
1. Uncomment `path('quiz/', include(('quiz.urls', 'quiz'), namespace='quiz')),` in `hultprize/urls.py` (line 21).
2. Uncomment `<!-- <a href="/quiz" class="nav-link">Quiz</a> -->` in `teams/templates/base.html` (line 76).
3. Update the hardcoded quiz window in `quiz/views.py` (lines 11–12):
   ```python
   QUIZ_START_TIME = IST.localize(datetime(2024, 11, 3, 18, 38, 0))
   QUIZ_END_TIME = IST.localize(datetime(2024, 11, 3, 20, 30, 0))
   ```
4. In `/admin/`, create **Categories** and **Questions** (with inline **Choices** for `mcq` questions, or `correct_answer` for `text` questions).

**How Quiz Timing & Scoring Work (`quiz/views.py`):**
- **Question Durations**:
  - Standard MCQ: `30` seconds
  - Text Input (`question_type == 'text'`): `50` seconds
  - Long MCQ (`len(question_text) > 150`): `150` seconds
- **Scoring**: Up to `MAX_POINTS = 100` per question, scaled by `time_remaining / question_duration`.
- **Leaderboard**: Cumulative points are stored in `Leaderboard` and ranked at `/quiz/leaderboard`.

---

## 5. Student / User Workflows

### 5.1 Sign Up & Verification
1. User visits `/signup` (only accessible when `RegistrationsOpen.is_open == True`).
2. Email **must** match `@nitdgp.ac.in` (or a subdomain like `@bt.nitdgp.ac.in`).
3. Submitting creates a Django `User` and a linked `Team` object (`is_verified=False`, `is_leader=False`, unique `auth_token`).
4. An HTML verification email is sent with a link to `/verify/<auth_token>`.
5. Clicking the link sets `is_verified = True` and redirects to `/login`. Unverified users cannot log in.

### 5.2 Creating a Team (Team Leader)
1. Authenticated users go to `/team`, which routes non-leaders to `/join-team` and leaders to `/create-team` (users can also visit `/create-team` directly).
2. Leader enters a `team_name` and details (`fname`, `lname`, `email`, `phone`) for up to **3 teammates**.
3. Submitting:
   - Marks `is_leader = True`.
   - Creates `UnverifiedTeamMember` entries and sends invitation emails (`/leader-invitation/<token>`).
   - Once a teammate clicks their invitation link, they are moved into `TeamMember` (up to 3 `TeamMember` records + 1 leader = **4 members max**) and the leader receives a confirmation email.
   - Submitting the form with all member emails/phones empty deletes the team's `TeamMember` rows and resets `is_leader = False`.

### 5.3 Joining an Existing Team
1. Non-leaders visit `/join-team` to view teams that already have a `team_name` and at least one `TeamMember` slot.
2. Clicking **Request to Join** sends an email to that team's leader with an `/accept-invitation/<auth_token>` link.
3. **Cooldown**: A user can send **1 join request per 24 hours** (`can_request` + `can_request_timestamp`), unless the target team reaches 4 members (3 `TeamMember`s), which automatically resets `can_request = True`.
4. When the leader clicks the email link (while logged in), the requester is added as a `TeamMember` (if fewer than 3 `TeamMember`s exist) and receives an acceptance email.

### 5.4 Viewing Team & Password Reset
- `/my-team`: Shows the user's current team name, leader, and members (works whether the user is the leader or a `TeamMember`).
- `/request-password-reset`: Sends a password reset link using Django's `default_token_generator` to `/request-password-reset/confirm/<uidb64>/<token>/`.

---

## 6. URL & Endpoint Reference

### Public Routes (`teams/urls.py`)
| Path | View | Description |
| :--- | :--- | :--- |
| `/` | `home` | Competition landing page |
| `/faqs` | `faqs` | How to Register, Timeline, and FAQs |
| `/speakers` | `speakers` | Winners & Speakers by year |
| `/signup` | `handleSignUp` | Student registration (`@nitdgp.ac.in` only) |
| `/login` | `handleLogin` | User login |
| `/logout` | `handleLogout` | User logout (`POST` only) |
| `/token` | `token` | "Check your email to verify" notice page |
| `/verify/<auth_token>` | `verify` | Verifies user account |
| `/request-password-reset` | `forgotPassword` | Request password reset email |
| `/request-password-reset/confirm/<uidb64>/<token>/` | `reset_password_confirm` | Set new password |
| `/reset-token` | `resettoken` | "Password reset email sent" notice page |
| `/error` | `error` | 404 / error page |

### Authenticated & Team Routes (`teams/urls.py`)
| Path | View | Description |
| :--- | :--- | :--- |
| `/team` | `team` | Redirects to `/create-team` (leader) or `/join-team` (non-leader) |
| `/create-team` | `createTeam` | Create/manage team and invite up to 3 members |
| `/join-team` | `joinTeam` | Browse teams and send join requests |
| `/my-team` | `myTeam` | View current team details |
| `/leader-invitation/<token>` | `leaderInvitation` | Accept a team leader's email invite |
| `/accept-invitation/<auth_token>` | `acceptInvitation` | Leader accepts a student's join request (requires leader login) |

### Admin Routes
| Path | View | Description |
| :--- | :--- | :--- |
| `/admin/` | Django Admin | Full database & content administration |
| `/teamsCSV` | `teamsCSV` | Export formed teams & ungrouped users as `teams.csv` (staff/superuser only) |

### Quiz Routes (`quiz/urls.py` — currently commented out in `hultprize/urls.py`)
| Path | View | Description |
| :--- | :--- | :--- |
| `/quiz/` | `quiz_home` | Quiz landing page |
| `/quiz/start/` | `start_quiz` | Checks `QUIZ_START_TIME`/`QUIZ_END_TIME` and redirects to next unanswered question |
| `/quiz/question/<question_id>/` | `display_question` | Timed question view and answer submission (`UUID`) |
| `/quiz/leaderboard` | `leaderboard` | Ranked leaderboard |
| `/quiz/finished/` | `quiz_finished` | Quiz completion & final leaderboard |

---

## 7. Database Models Summary

### `teams/models.py`
- **`RegistrationsOpen`**: `is_open` (Boolean) — global registration switch.
- **`Team`**: 1-to-1 with `User`; stores `auth_token`, `is_verified`, `team_name`, `leader_phone_no`, `can_request`, `can_request_timestamp`, `request_sent_to`, `is_leader`.
- **`TeamMember`**: ForeignKey to `Team`; stores `first_name`, `last_name`, `phone_no`, `email`.
- **`UnverifiedTeamMember`**: ForeignKey to `Team`; pending invitations awaiting click on `token`.
- **`Faq`**: `question`, `answer`.
- **`Speaker`**: `name`, `about`, `photo` (`media/speakers/`), `year`.
- **`SpeakersFaq`**: ForeignKey to `Speaker`; `question`, `answer`.

### `quiz/models.py`
- **`Category`**: UUID primary key, `category_name`.
- **`Question`**: UUID PK, ForeignKey to `Category`, `question_text`, `question_type` (`text` or `mcq`), `marks`, `correct_answer`, `explanation`.
- **`Choice`**: UUID PK, ForeignKey to `Question`, `choice_text`, `is_correct`.
- **`UserResponse`**: ForeignKey to `User` & `Question`, `answer_text`, `selected_choice`, `submission_time`.
- **`Leaderboard`**: 1-to-1 with `User`, `points`.

---

## 8. Production & Deployment Notes

1. **Security & Hosts (`hultprize/settings.py`)**:
   - Keep `DEBUG = False` in production.
   - Set `SECRET_KEY` in the process environment before starting WSGI/ASGI.
   - Restrict `ALLOWED_HOSTS` from `['*']` to your actual domain(s) (e.g., `['hult.edcnitd.co.in']`).
   - `CSRF_TRUSTED_ORIGINS` is currently configured for `https://hult.edcnitd.co.in`, `http://hult.edcnitd.co.in`, and localhost/0.0.0.0 on port `8000`.
2. **Hardcoded Domain in Emails (`teams/views.py`)**:
   - Verification (`sendMail`), team invitations (`createTeam`), join requests (`joinTeam`), and acceptance emails (`leaderInvitation`, `acceptInvitation`) hardcode `https://hult.edcnitd.co.in/...` in email links. Only `forgotPassword` uses `request.build_absolute_uri(...)`. If deploying to a new domain or testing email links locally, update those URLs in `teams/views.py`.
3. **Static & Media Files**:
   - Run `python manage.py collectstatic --noinput` on every deploy so WhiteNoise serves updated CSS/JS/assets from `staticfiles/`.
   - Ensure your web server (e.g., Nginx) serves `/media/` from `MEDIA_ROOT` (`media/`), where speaker photos are uploaded, since `DEBUG = False`.
4. **Testing**:
   - `teams/tests.py` and `quiz/tests.py` are currently empty placeholders. Test critical flows (signup, verification, team creation, join requests, CSV export) manually in staging before going live.
