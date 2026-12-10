# Courseway — Course Enrollment System

A Flask and MongoDB course enrollment app. Students can create accounts, browse courses, enroll, and leave courses. Administrators can manage course details and view enrollment records.

## Connect MongoDB

Choose either a MongoDB Community Server running on your computer or a MongoDB Atlas cluster.

### Option A: Local MongoDB

1. Install MongoDB Community Server for Windows and select the option to install it as a Windows service. The installer can start the service when installation finishes. See the [official Windows installation guide](https://www.mongodb.com/docs/manual/administration/install-community-windows/).
2. Check that the **MongoDB** service is running in the Windows Services app.
3. Keep the local connection settings in `.env`:

   ```dotenv
   MONGO_URI=mongodb://127.0.0.1:27017/course_enrollment
   MONGO_DB_NAME=course_enrollment
   ```

### Option B: MongoDB Atlas

1. Create an Atlas deployment and a **database user** for the app.
2. Add your current IP address to the project's IP access list.
3. In Atlas, choose **Connect → Drivers** and copy the Python driver connection string. Replace the username, password, and database name, then put the URI in `.env`:

   ```dotenv
   MONGO_URI=mongodb+srv://<db-user>:<db-password>@<cluster-host>/course_enrollment?retryWrites=true&w=majority
   MONGO_DB_NAME=course_enrollment
   ```

   If the password has characters such as `@`, `:`, `/`, or `#`, URL-encode those characters before putting it in the URI. Follow MongoDB's [Atlas connection steps](https://www.mongodb.com/docs/atlas/connect-to-database-deployment/) if you need help finding the connection string or configuring the database user and IP access list.

## Run the app

From PowerShell in the project folder:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Before running, set `MONGO_URI`, `SECRET_KEY`, `JWT_SECRET_KEY`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD` in `.env`. The local `.env` currently contains demo values and points to local MongoDB. The app checks the MongoDB connection at startup and reports a clear error if it cannot connect. On first startup, it creates the required indexes, creates the configured administrator if needed, and inserts four example courses when the courses collection is empty.

Open `http://127.0.0.1:5000`. With the included local demo `.env`, the admin login is `admin@example.com` / `courseway-demo-2026!`.

## Pages

- **Explore courses:** browse, search, and filter active courses; see instructor and available seats.
- **Sign in / Create account:** register as a student or sign in. The configured admin account is seeded from environment settings.
- **My learning:** view active enrollments and leave a course.
- **Admin dashboard:** view totals, create and edit courses, hide courses, and review enrollment records.

The browser UI is served from `templates/index.html`, with styling and interaction code in `static/css` and `static/js`. It makes same-origin JSON requests to Flask.

## Data layout

MongoDB creates a `course_enrollment` database containing `users`, `courses`, and `enrollments` collections. Documents use MongoDB ObjectIds. Indexes enforce unique account emails and one enrollment record per student/course pair. Course seat counts are reserved with a conditional atomic MongoDB update.

## API outline

All endpoints are under `/api`. Protected routes expect `Authorization: Bearer <access_token>`. IDs in URLs are MongoDB ObjectId strings returned by the API.

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| POST | `/auth/register` | Create account and return token | Public |
| POST | `/auth/login` | Verify credentials and return token | Public |
| GET | `/auth/me` | Return signed-in account | Student/Admin |
| GET | `/courses?q=&category=` | List active courses with optional search/filter | Public |
| GET | `/courses/<id>` | Read one active course | Public |
| GET | `/enrollments/mine` | List signed-in student's active enrollments | Student |
| POST | `/enrollments/<course_id>` | Enroll the signed-in student | Student |
| DELETE | `/enrollments/<course_id>` | Leave an active enrollment | Student |
| GET | `/admin/overview` | Course, student, and enrollment totals | Admin |
| GET / POST | `/admin/courses` | List all courses / create a course | Admin |
| PUT / DELETE | `/admin/courses/<id>` | Update / hide a course | Admin |
| GET | `/admin/enrollments` | Review enrollment records | Admin |
| GET | `/health` | Check API and MongoDB connection | Public |

## Design notes

- `app.py` creates the Flask app, checks MongoDB, creates indexes and demo data, and registers route blueprints. `extensions.py` manages the MongoDB client and shared Flask extensions. `models/` contains MongoDB document operations. `routes/` separates auth, course browsing, student enrollment, and admin operations.
- Request flow: browser → JSON request → Flask route → JWT and role checks → PyMongo collection operation → JSON response → browser updates the page.
- Passwords are hashed with bcrypt. Missing or invalid tokens receive `401`; a student calling an admin endpoint receives `403`. Request logs do not include passwords or request bodies.

## Quick checks

1. `GET /api/health` returns `200` and reports `"database":"connected"`.
2. Register a student at `POST /api/auth/register`; repeating the same email returns `409`.
3. Sign in at `POST /api/auth/login` with a wrong password and confirm it returns `401`.
4. Get a course ID from `GET /api/courses`, then use the student token to `POST /api/enrollments/<course_id>`; repeating it returns `409`. `DELETE` on that endpoint leaves the course and frees a seat.
5. A student token gets `403` from `GET /api/admin/overview`; the admin token can create and update courses and read enrollment records.
