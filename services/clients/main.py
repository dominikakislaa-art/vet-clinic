"""Сервис клиентов: владельцы и питомцы.

Порт 8001, своя база clients.db.
"""

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import ForeignKey, String, create_engine, or_, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

engine = create_engine(
    "sqlite:///./clients.db",
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Owner(Base):
    """Владелец питомца."""

    __tablename__ = "owners"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str] = mapped_column(String(30), default="")

    pets: Mapped[list["Pet"]] = relationship(back_populates="owner")


class Pet(Base):
    """Питомец. Принадлежит одному владельцу."""

    __tablename__ = "pets"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    species: Mapped[str] = mapped_column(String(50), default="кошка")
    breed: Mapped[str] = mapped_column(String(100), default="")
    owner_id: Mapped[int] = mapped_column(ForeignKey("owners.id"))

    owner: Mapped[Owner] = relationship(back_populates="pets")

    @property
    def owner_name(self) -> str:
        return self.owner.full_name


Base.metadata.create_all(engine)

app = FastAPI(title="Clients", description="Владельцы и питомцы")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- схемы ---------------------------------------------------------------

class OwnerIn(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    phone: str = Field(default="", max_length=30)


class OwnerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    phone: str


class PetIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    species: str = Field(default="кошка", max_length=50)
    breed: str = Field(default="", max_length=100)
    owner_id: int


class PetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    species: str
    breed: str
    owner_id: int
    owner_name: str


# --- ручки ---------------------------------------------------------------

@app.get("/health")
def health():
    return {"service": "clients", "status": "ok"}


@app.post("/owners", response_model=OwnerOut, status_code=201)
def create_owner(data: OwnerIn, db=Depends(get_db)):
    owner = Owner(full_name=data.full_name.strip(), phone=data.phone.strip())
    db.add(owner)
    db.commit()
    db.refresh(owner)
    return owner


@app.get("/owners", response_model=list[OwnerOut])
def list_owners(db=Depends(get_db)):
    return db.scalars(select(Owner).order_by(Owner.id)).all()


@app.post("/pets", response_model=PetOut, status_code=201)
def create_pet(data: PetIn, db=Depends(get_db)):
    if db.get(Owner, data.owner_id) is None:
        raise HTTPException(status_code=400, detail="Нет такого владельца")

    pet = Pet(
        name=data.name.strip(),
        species=data.species.strip(),
        breed=data.breed.strip(),
        owner_id=data.owner_id,
    )
    db.add(pet)
    db.commit()
    db.refresh(pet)
    return pet


@app.get("/pets", response_model=list[PetOut])
def list_pets(
    q: str | None = None,
    owner_id: int | None = None,
    species: str | None = None,
    db=Depends(get_db),
):
    stmt = select(Pet).join(Owner)
    if q:
        stmt = stmt.where(or_(Pet.name.ilike(f"%{q}%"), Owner.full_name.ilike(f"%{q}%")))
    if owner_id:
        stmt = stmt.where(Pet.owner_id == owner_id)
    if species:
        stmt = stmt.where(Pet.species == species)
    return db.scalars(stmt.order_by(Pet.id)).all()


@app.get("/pets/{pet_id}", response_model=PetOut)
def get_pet(pet_id: int, db=Depends(get_db)):
    pet = db.get(Pet, pet_id)
    if pet is None:
        raise HTTPException(status_code=404, detail="Питомец не найден")
    return pet
