from contextlib import asynccontextmanager
from typing import Annotated
from datetime import date, datetime
from datetime import date, datetime, time, timedelta
from enum import Enum

from pydantic import BaseModel

from schema import ExerciseBase, Exercise, ExerciseCreate, ExerciseName, ExerciseType, ExerciseNameCreate, DB
from fastapi import Depends, FastAPI, HTTPException, Query
from sqlmodel import Field, Session, SQLModel, create_engine, select, table





##############
##### DB #####
##############
sqlite_file_name = "database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

connect_args = {"check_same_thread": False}
engine = create_engine(sqlite_url, connect_args=connect_args)

# def create_db_and_tables():
#    SQLModel.metadata.create_all(engine) 
#
# def get_session():
#     with Session(engine) as session:
#         yield session



db = DB(engine)
SessionDep = Annotated[Session, Depends(db.get_session)]

@asynccontextmanager
async def lifespan(app: FastAPI):
    db.create_db_and_tables()
    yield
    

#################
###### API ######
#################
app = FastAPI(lifespan=lifespan)



@app.post("/exercise/", response_model=Exercise)
def create_exercise(exercise_req:ExerciseCreate, session: SessionDep) -> Exercise:
    return db.add_exercise_row(exercise_req=exercise_req, session=session)

class GetExercisesRequest(BaseModel):
    exercise_name: ExerciseName 
    start_date: datetime | None = datetime.today()
    end_date: datetime | None = datetime.now()
    offset: int | None = 0
    limit: int | None = 100


@app.get("/exercise/")
def read_exercises(
    exercise_req: GetExercisesRequest,
    session: SessionDep,
) -> list[Exercise]:
    start_dt = datetime.combine(exercise_req.start_date, time.min) # pyright: ignore
    end_dt = datetime.combine(exercise_req.end_date + timedelta(days=1), time.min) # pyright: ignore

    statement = select(Exercise).where(
    Exercise.date >= start_dt,
    Exercise.date < end_dt,
    )


    if exercise_req.exercise_name.value != "all":
        statement = statement.where(
            Exercise.exercise_name == exercise_req.exercise_name
        )

    statement = statement.offset(exercise_req.offset).limit(exercise_req.limit)

    exercises = session.exec(statement).all()
    return list(exercises)

