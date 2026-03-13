# Smart Attendance System (PIN + Face, Course and Session based)

## Setup
1) Create venv
python -m venv .venv

2) Activate venv
Windows CMD:
.venv\Scripts\activate

3) Install
pip install -r requirements.txt

4) Copy env
copy .env.example .env

5) Run
uvicorn app.main:app --reload

Open docs:
http://127.0.0.1:8000/docs

## Workflow

### Lecturer setup
1) POST /courses
2) POST /sessions

### Student setup
1) POST /students/register
2) POST /auth/login then Authorize in Swagger
3) POST /face/enroll

### Mark attendance
Option A PIN:
POST /attendance/mark-with-pin/{session_id}

Option B Face:
POST /attendance/mark-with-face/{session_id}