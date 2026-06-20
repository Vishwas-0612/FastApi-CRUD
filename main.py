from fastapi import Depends, FastAPI, HTTPException
# from random import randint  
from datetime import datetime
from typing import Any,Annotated, Generic, TypeVar
from pydantic import BaseModel
from sqlmodel import Field, create_engine, SQLModel,Session,select
from contextlib import asynccontextmanager

class Campaign(SQLModel, table=True):
    campaign_id: int | None = Field(default=None,primary_key=True)
    name: str = Field(index=True)
    due_date: datetime | None = Field(default=None, index=True)
    created_at: datetime | None=Field(default_factory=datetime.now,nullable=True ,index=True)

class CampaignCreate(SQLModel):
    name: str
    due_date: datetime | None = None

sqlite_file_name="database.db"
sqlite_url=f"sqlite:///{sqlite_file_name}"

connect_args={"check_same_thread": False}
engine=create_engine(sqlite_url, connect_args=connect_args)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session

Sessiondep=Annotated[Session, Depends(get_session)]

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    with Session(engine) as session:
        # if there are no campaigns in the DB, add some defaults
        if not session.exec(select(Campaign)).first():
            session.add_all([
                Campaign(name="Campaign 1", due_date=datetime.now()),
                Campaign(name="Campaign 2", due_date=datetime.now()),
                Campaign(name="Campaign 3", due_date=datetime.now())
            ])
            session.commit()
    yield


app = FastAPI(root_path="/api/v1", lifespan=lifespan)

T=TypeVar("T")
class Response(BaseModel, Generic[T]):
    data: T
@app.get("/")
async def root():
    return {"message": "Hello World"}
@app.get("/campaigns", response_model=Response[list[Campaign]])
async def read_campaigns(session: Sessiondep): 
    data = session.exec(select(Campaign)).all()
    return {"data": data}

@app.get("/campaigns/{id}", response_model=Response[Campaign])
async def read_campaign(id: int, session: Sessiondep):
    data=session.get(Campaign, id)
    if not data:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return {"data": data}

@app.post("/campaigns", response_model=Response[Campaign], status_code=201)
async def create_campaign(campaign: CampaignCreate, session:Sessiondep):
    db_campaign=Campaign.model_validate(campaign)
    session.add(db_campaign)
    session.commit()
    session.refresh(db_campaign)
    return {"data": db_campaign}

@app.put(f"/campaign/{id}", response_model=Response[Campaign])
async def update_campaign(id:int, campaign: CampaignCreate, session: Sessiondep):
    data=session.get(Campaign, id)
    if not data:
        raise HTTPException(status_code=404, detail="Campaign not found")
    data.name=campaign.name
    data.due_date=campaign.due_date
    session.add(data)
    session.commit()
    session.refresh(data)
    return {"data": data}


@app.delete("/campaign/{id}", status_code=204)
async def delete_campaign(id:int, session: Sessiondep):
    data=session.get(Campaign, id)
    if not data:
        raise HTTPException(status_code=404, detail="Campaign not found")
    session.delete(data)
    session.commit()


# data =[
#     {
#         "campaign_id": 1,
#         "name": "Campaign 1",
#         "due_date": datetime.now(),
#         "created_at": datetime.now()
#     },
#     {
#         "campaign_id": 2,
#         "name": "Campaign 2",
#         "due_date": datetime.now(),
#         "created_at": datetime.now(),
#     },
#     {
#         "campaign_id": 3,
#         "name": "Campaign 3",
#         "due_date": datetime.now(),
#         "created_at": datetime.now(),
#     }
# ]

# @app.get("/campaigns")
# async def read_campaigns():
#     return {"campaigns": data}

# @app.get("/campaigns/{id}")
# async def read_campaign(id:int):
#     for campaign in data:
#         if campaign.get("campaign_id")==id:
#             return {"campaign": campaign}
#     raise HTTPException(status_code=404, detail="Campaign not found")

# @app.post("/campaigns", status_code=201)
# async def create_campaign(body: dict[str, Any]):

#     new_campaign={
#         "campaign_id": randint(100,1000),
#         "name": body.get("name"),
#         "due_date": datetime.now(),
#         "created_at": datetime.now()
#     }

#     data.append(new_campaign)
#     return {"campaign": new_campaign}

# @app.put("/campaigns/{id}")
# async def update_campaign(id:int, body: dict[str, Any]):
#     for index, campaign in enumerate(data):
#         if campaign.get("campaign_id")==id:
            
#             updated_campaign={
#                 "campaign_id": id,
#                 "name": body.get("name"),
#                 "due_date": datetime.now(),
#                 "created_at": campaign.get("created_at")
#             }

#             data[index]=updated_campaign
#             return {"campaign": updated_campaign}
#     raise HTTPException(status_code=404, detail="Campaign not found")


# @app.delete("/campaigns/{id}")
# async def delete_campaign(id:int):
#     for index, campaign in enumerate(data):
#         if campaign.get("campaign_id")==id:
#             data.pop(index)
#             return Response(status_code=204)
#     raise HTTPException(status_code=404, detail="Campaign not found")
