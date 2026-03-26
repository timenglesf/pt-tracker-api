from contextlib import asynccontextmanager
from datetime import datetime, time, timedelta
from enum import Enum
from os import getenv
from typing import Annotated, List

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy.engine import Engine
from sqlmodel import Session, create_engine, select
from dotenv import load_dotenv

from schema import DB, Exercise, ExerciseCreate, ExerciseName, ExerciseNameDisplay


class DBPlatformName(Enum):
    sqlite = "sqlite"
    postgres = "postgres"


load_dotenv()
##############
##### DB #####
##############
db_platform: DBPlatformName = DBPlatformName(getenv("DB_PLATFORM", "sqlite"))

sqlite_file_name: str = getenv("SQLITE_FILE", "database.db")
sqlite_url = f"sqlite:///{sqlite_file_name}"

postgres_host = getenv("POSTGRES_HOST")
host = "aws-0-us-west-2.pooler.supabase.com"
postgres_port = getenv("POSTGRES_PORT")
port = 6543
database = "postgres"
postgres_user = getenv("POSTGRES_USER")
user = "postgres.yghsngosgtbgtgquxixz"


postgres_uri = f"postgresql://{user}:jbWkttG3YmVmdHEI@{host}:{port}/{database}"


connect_args = {"check_same_thread": False}
engine: Engine

if db_platform == DBPlatformName.postgres:
    engine = create_engine(postgres_uri)
else:
    engine = create_engine(sqlite_url, connect_args=connect_args)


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

### API Key ###
security_header = HTTPBearer(scheme_name="Bearer")
api_key = getenv("API_KEY")
if api_key is None:
    raise ValueError("Missing env variable 'API_KEY'.")
print(f"api key: {api_key}")


def token_valid(api_tkn: str) -> bool:
    print(api_key, api_tkn)
    return api_tkn == api_key


### ENDPOINTS ###
def respond_invalid_tkn(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security_header)],
) -> None:
    if credentials.scheme.lower() != "bearer" or not token_valid(
        credentials.credentials
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Bearer"},
        )


@app.post(
    "/exercise/",
    response_model=Exercise,
    dependencies=[Depends(respond_invalid_tkn)],
)
def create_exercise(
    exercise_req: ExerciseCreate,
    session: SessionDep,
):
    if exercise_req.exercise_name.value == "run" and exercise_req.distance is None:
        print(exercise_req.distance)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="distance field required",
        )
    return db.add_exercise_row(exercise_req=exercise_req, session=session)


class GetExercisesRequest(BaseModel):
    exercise_name: ExerciseName
    start_date: datetime | None = datetime.today()
    end_date: datetime | None = datetime.now()
    offset: int | None = 0
    limit: int | None = 100


@app.get(
    "/exercise/",
    response_model=List[Exercise],
    dependencies=[Depends(respond_invalid_tkn)],
)
def read_exercises(
    exercise_req: GetExercisesRequest,
    session: SessionDep,
) -> list[Exercise]:
    start_dt = datetime.combine(exercise_req.start_date, time.min)  # pyright: ignore
    end_dt = datetime.combine(
        exercise_req.end_date + timedelta(days=1), time.min  # pyright: ignore
    )  # pyright: ignore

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


@app.get(
    "/names/",
    dependencies=[Depends(respond_invalid_tkn)],
)
def read_exercise_names():
    return list(ExerciseNameDisplay)
