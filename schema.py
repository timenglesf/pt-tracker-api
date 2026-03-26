from typing import Annotated
from datetime import datetime
from enum import Enum

from sqlalchemy import Engine


from fastapi import Depends
from sqlmodel import Field, Session, SQLModel


class ExerciseUnit(Enum):
    seconds = "seconds"
    reps = "reps"


class ExerciseName(Enum):
    all = "all"
    meditate = "meditate"
    pushup = "push_up"
    plank = "plank"
    run = "run"
    situp = "sit_up"
    squat = "sqaut"


class ExerciseNameDisplay(Enum):
    meditate = "meditate"
    pushup = "push up"
    plank = "plank"
    run = "run"
    situp = "sit up"
    squat = "sqaut"


######################
####### SCHEMA #######
######################
class ExerciseBase(SQLModel):
    exercise_name: ExerciseName = Field(index=True)
    unit: ExerciseUnit
    value: int = 0
    note: str | None = None
    distance: float | None = None


# Passing in ExerciseBase, which is a SQLModel allows this to
# inhert SQLModel
class Exercise(ExerciseBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    date: datetime = Field(default_factory=datetime.now)


class ExerciseCreate(ExerciseBase):
    pass


### EXERCISE TYPES ROWS ###
class ExerciseTypeBase(SQLModel):
    exercise_name: str = Field(unique=True)
    unit: ExerciseUnit


class ExerciseType(ExerciseTypeBase):
    id: int | None = Field(default=None, primary_key=True)


class ExerciseNameCreate(ExerciseType):
    pass


##############
##### DB #####
##############
class DB:

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.SessionDep = Annotated[Session, Depends(self.get_session)]

    def get_session(self):
        with Session(self.engine) as session:
            yield session

    def create_db_and_tables(self):
        SQLModel.metadata.create_all(self.engine)

    ## Exercise
    def add_exercise_row(
        self, exercise_req: ExerciseCreate, session: Session
    ) -> Exercise:
        db_exercise = Exercise.model_validate(exercise_req)
        session.add(db_exercise)
        session.commit()
        session.refresh(db_exercise)
        return db_exercise
