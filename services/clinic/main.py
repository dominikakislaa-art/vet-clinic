"""Сервис клиники: врачи, услуги, приёмы, вакцинации.

Порт 8002, своя база clinic.db.
Питомцы здесь не хранятся — только их id (они живут в сервисе клиентов).
"""

from datetime import date as Date
from datetime import datetime, time, timedelta

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

engine = create_engine(
    "sqlite:///./clinic.db",
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

STATUSES = {"planned", "done", "cancelled"}


class Base(DeclarativeBase):
    pass


class Doctor(Base):
    """Врач клиники."""

    __tablename__ = "doctors"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200))
    specialization: Mapped[str] = mapped_column(String(100), default="терапевт")


class Service(Base):
    """Услуга: консультация, вакцинация, операция и т.д."""

    __tablename__ = "services"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    price: Mapped[float] = mapped_column(default=0)


class Appointment(Base):
    """Приём питомца у врача."""

    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(primary_key=True)
    pet_id: Mapped[int] = mapped_column()  # id питомца из другого сервиса
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"))
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id"))
    starts_at: Mapped[datetime] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(20), default="planned")
    diagnosis: Mapped[str] = mapped_column(String(500), default="")
    price: Mapped[float] = mapped_column(default=0)

    doctor: Mapped[Doctor] = relationship()
    service: Mapped[Service] = relationship()

    @property
    def doctor_name(self) -> str:
        return self.doctor.full_name

    @property
    def service_name(self) -> str:
        return self.service.name


class Vaccination(Base):
    """Прививка питомца и дата следующей."""

    __tablename__ = "vaccinations"

    id: Mapped[int] = mapped_column(primary_key=True)
    pet_id: Mapped[int] = mapped_column()
    vaccine: Mapped[str] = mapped_column(String(200))
    date: Mapped[Date] = mapped_column()
    next_date: Mapped[Date] = mapped_column()


Base.metadata.create_all(engine)

app = FastAPI(title="Clinic", description="Врачи, услуги, приёмы, вакцинации")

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

class DoctorIn(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    specialization: str = Field(default="терапевт", max_length=100)


class DoctorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    specialization: str


class ServiceIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    price: float = Field(ge=0)


class ServiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price: float


class AppointmentIn(BaseModel):
    pet_id: int
    doctor_id: int
    service_id: int
    starts_at: datetime


class RescheduleIn(BaseModel):
    starts_at: datetime


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pet_id: int
    doctor_id: int
    service_id: int
    starts_at: datetime
    status: str
    diagnosis: str
    price: float
    doctor_name: str
    service_name: str


class CompleteIn(BaseModel):
    diagnosis: str = Field(min_length=1, max_length=500)


class VaccinationIn(BaseModel):
    pet_id: int
    vaccine: str = Field(min_length=1, max_length=200)
    date: Date
    next_date: Date | None = None


class VaccinationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pet_id: int
    vaccine: str
    date: Date
    next_date: Date


# --- ручки ---------------------------------------------------------------

@app.get("/health")
def health():
    return {"service": "clinic", "status": "ok"}


@app.post("/doctors", response_model=DoctorOut, status_code=201)
def create_doctor(data: DoctorIn, db=Depends(get_db)):
    doctor = Doctor(full_name=data.full_name.strip(), specialization=data.specialization.strip())
    db.add(doctor)
    db.commit()
    db.refresh(doctor)
    return doctor


@app.get("/doctors", response_model=list[DoctorOut])
def list_doctors(db=Depends(get_db)):
    return db.scalars(select(Doctor).order_by(Doctor.id)).all()


@app.post("/services", response_model=ServiceOut, status_code=201)
def create_service(data: ServiceIn, db=Depends(get_db)):
    service = Service(name=data.name.strip(), price=data.price)
    db.add(service)
    db.commit()
    db.refresh(service)
    return service


@app.get("/services", response_model=list[ServiceOut])
def list_services(db=Depends(get_db)):
    return db.scalars(select(Service).order_by(Service.id)).all()


@app.post("/appointments", response_model=AppointmentOut, status_code=201)
def create_appointment(data: AppointmentIn, db=Depends(get_db)):
    doctor = db.get(Doctor, data.doctor_id)
    if doctor is None:
        raise HTTPException(status_code=400, detail="Нет такого врача")

    service = db.get(Service, data.service_id)
    if service is None:
        raise HTTPException(status_code=400, detail="Нет такой услуги")

    # BR-1: у врача не может быть двух приёмов в одно и то же время
    busy = db.scalar(
        select(Appointment).where(
            Appointment.doctor_id == data.doctor_id,
            Appointment.starts_at == data.starts_at,
            Appointment.status != "cancelled",
        )
    )
    if busy is not None:
        raise HTTPException(
            status_code=400,
            detail="У этого врача уже есть приём на это время",
        )

    appointment = Appointment(
        pet_id=data.pet_id,
        doctor_id=data.doctor_id,
        service_id=data.service_id,
        starts_at=data.starts_at,
        status="planned",
        diagnosis="",
        price=service.price,  # BR-4: цена фиксируется при записи
    )
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    return appointment


@app.get("/appointments", response_model=list[AppointmentOut])
def list_appointments(
    date_from: Date | None = None,
    date_to: Date | None = None,
    doctor_id: int | None = None,
    status: str | None = None,
    pet_id: int | None = None,
    db=Depends(get_db),
):
    stmt = select(Appointment)

    if date_from:
        stmt = stmt.where(Appointment.starts_at >= datetime.combine(date_from, time.min))
    if date_to:
        stmt = stmt.where(
            Appointment.starts_at < datetime.combine(date_to + timedelta(days=1), time.min)
        )
    if doctor_id:
        stmt = stmt.where(Appointment.doctor_id == doctor_id)
    if status:
        stmt = stmt.where(Appointment.status == status)
    if pet_id:
        stmt = stmt.where(Appointment.pet_id == pet_id)

    return db.scalars(stmt.order_by(Appointment.starts_at, Appointment.id)).all()


@app.post("/appointments/{appointment_id}/complete", response_model=AppointmentOut)
def complete_appointment(appointment_id: int, data: CompleteIn, db=Depends(get_db)):
    appointment = db.get(Appointment, appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Приём не найден")
    if appointment.status != "planned":
        raise HTTPException(status_code=400, detail="Приём уже завершён или отменён")

    # BR-2: нельзя завершить приём без диагноза
    diagnosis = data.diagnosis.strip()
    if not diagnosis:
        raise HTTPException(status_code=400, detail="Нужно указать диагноз")

    appointment.diagnosis = diagnosis
    appointment.status = "done"
    db.commit()
    db.refresh(appointment)
    return appointment


@app.post("/appointments/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel_appointment(appointment_id: int, db=Depends(get_db)):
    appointment = db.get(Appointment, appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Приём не найден")
    if appointment.status != "planned":
        raise HTTPException(
            status_code=400,
            detail="Отменить можно только запланированный приём",
        )

    appointment.status = "cancelled"
    db.commit()
    db.refresh(appointment)
    return appointment


@app.post("/appointments/{appointment_id}/reschedule", response_model=AppointmentOut)
def reschedule_appointment(appointment_id: int, data: RescheduleIn, db=Depends(get_db)):
    appointment = db.get(Appointment, appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Приём не найден")
    if appointment.status != "planned":
        raise HTTPException(
            status_code=400,
            detail="Перенести можно только запланированный приём",
        )

    busy = db.scalar(
        select(Appointment).where(
            Appointment.id != appointment_id,
            Appointment.doctor_id == appointment.doctor_id,
            Appointment.starts_at == data.starts_at,
            Appointment.status != "cancelled",
        )
    )
    if busy is not None:
        raise HTTPException(
            status_code=400,
            detail="У этого врача уже есть приём на это время",
        )

    appointment.starts_at = data.starts_at
    db.commit()
    db.refresh(appointment)
    return appointment


@app.post("/vaccinations", response_model=VaccinationOut, status_code=201)
def create_vaccination(data: VaccinationIn, db=Depends(get_db)):
    # BR-6: если дата следующей не указана — через год
    next_date = data.next_date or (data.date + timedelta(days=365))

    vaccination = Vaccination(
        pet_id=data.pet_id,
        vaccine=data.vaccine.strip(),
        date=data.date,
        next_date=next_date,
    )
    db.add(vaccination)
    db.commit()
    db.refresh(vaccination)
    return vaccination


@app.get("/vaccinations", response_model=list[VaccinationOut])
def list_vaccinations(
    pet_id: int | None = None,
    from_date: Date | None = None,
    to_date: Date | None = None,
    db=Depends(get_db),
):
    stmt = select(Vaccination)
    if pet_id:
        stmt = stmt.where(Vaccination.pet_id == pet_id)
    if from_date:
        stmt = stmt.where(Vaccination.next_date >= from_date)
    if to_date:
        stmt = stmt.where(Vaccination.next_date <= to_date)
    return db.scalars(stmt.order_by(Vaccination.next_date)).all()
