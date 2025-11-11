"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pathlib import Path
import os

from sqlmodel import select

from .db import create_db_and_tables, get_session
from .models import Activity, Participant


app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent, "static")), name="static")


# Create DB and tables on startup
create_db_and_tables()


def _seed_default_activities_if_empty():
    session = get_session()
    count = session.exec(select(Activity)).first()
    if not count:
        seed = [
            ("Chess Club", "Learn strategies and compete in chess tournaments", "Fridays, 3:30 PM - 5:00 PM", 12, ["michael@mergington.edu", "daniel@mergington.edu"]),
            ("Programming Class", "Learn programming fundamentals and build software projects", "Tuesdays and Thursdays, 3:30 PM - 4:30 PM", 20, ["emma@mergington.edu", "sophia@mergington.edu"]),
            ("Gym Class", "Physical education and sports activities", "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM", 30, ["john@mergington.edu", "olivia@mergington.edu"]),
            ("Soccer Team", "Join the school soccer team and compete in matches", "Tuesdays and Thursdays, 4:00 PM - 5:30 PM", 22, ["liam@mergington.edu", "noah@mergington.edu"]),
            ("Basketball Team", "Practice and play basketball with the school team", "Wednesdays and Fridays, 3:30 PM - 5:00 PM", 15, ["ava@mergington.edu", "mia@mergington.edu"]),
            ("Art Club", "Explore your creativity through painting and drawing", "Thursdays, 3:30 PM - 5:00 PM", 15, ["amelia@mergington.edu", "harper@mergington.edu"]),
            ("Drama Club", "Act, direct, and produce plays and performances", "Mondays and Wednesdays, 4:00 PM - 5:30 PM", 20, ["ella@mergington.edu", "scarlett@mergington.edu"]),
            ("Math Club", "Solve challenging problems and participate in math competitions", "Tuesdays, 3:30 PM - 4:30 PM", 10, ["james@mergington.edu", "benjamin@mergington.edu"]),
            ("Debate Team", "Develop public speaking and argumentation skills", "Fridays, 4:00 PM - 5:30 PM", 12, ["charlotte@mergington.edu", "henry@mergington.edu"]),
        ]

        for name, desc, sched, maxp, participants in seed:
            activity = Activity(name=name, description=desc, schedule=sched, max_participants=maxp)
            session.add(activity)
            session.commit()
            session.refresh(activity)
            for email in participants:
                part = Participant(email=email, activity_id=activity.id)
                session.add(part)
            session.commit()

    session.close()


_seed_default_activities_if_empty()


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    session = get_session()
    activities = session.exec(select(Activity)).all()
    result = {}
    for act in activities:
        parts = session.exec(select(Participant).where(Participant.activity_id == act.id)).all()
        result[act.name] = {
            "description": act.description,
            "schedule": act.schedule,
            "max_participants": act.max_participants,
            "participants": [p.email for p in parts],
        }
    session.close()
    return result


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str):
    """Sign up a student for an activity"""
    session = get_session()
    activity = session.exec(select(Activity).where(Activity.name == activity_name)).first()
    if not activity:
        session.close()
        raise HTTPException(status_code=404, detail="Activity not found")

    existing = session.exec(select(Participant).where(Participant.activity_id == activity.id, Participant.email == email)).first()
    if existing:
        session.close()
        raise HTTPException(status_code=400, detail="Student is already signed up")

    count = session.exec(select(Participant).where(Participant.activity_id == activity.id)).count()
    if activity.max_participants and count >= activity.max_participants:
        session.close()
        raise HTTPException(status_code=409, detail="Activity is full")

    participant = Participant(email=email, activity_id=activity.id)
    session.add(participant)
    session.commit()
    session.close()
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(activity_name: str, email: str):
    """Unregister a student from an activity"""
    session = get_session()
    activity = session.exec(select(Activity).where(Activity.name == activity_name)).first()
    if not activity:
        session.close()
        raise HTTPException(status_code=404, detail="Activity not found")

    participant = session.exec(select(Participant).where(Participant.activity_id == activity.id, Participant.email == email)).first()
    if not participant:
        session.close()
        raise HTTPException(status_code=400, detail="Student is not signed up for this activity")

    session.delete(participant)
    session.commit()
    session.close()
    return {"message": f"Unregistered {email} from {activity_name}"}
