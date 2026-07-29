from datetime import datetime

from pydantic import BaseModel, Field


class DatosPersona(BaseModel):
    nombre: str
    dni: str
    cuitCuil: str
    direccion: str
    telefono: str
    email: str
    estadoCivil: str


class DatosConyuge(BaseModel):
    nombre: str = ""
    dni: str = ""
    fechaNacimiento: str = ""


class DatosConyugeSection(BaseModel):
    tiene: bool = False
    datos: DatosConyuge | None = None


class DatosHijo(BaseModel):
    nombre: str = ""
    dni: str = ""
    fechaNacimiento: str = ""


class DatosVivienda(BaseModel):
    matriculaRpa: str = ""
    padronMunicipal: str = ""
    padron: str = ""
    nomenclador: str = ""
    superficie: str = ""
    detalles: str = ""
    direccion: str = ""
    departamento: str = ""


class TramitePayload(BaseModel):
    nivelAcceso: int | None = None
    persona: DatosPersona
    vivienda: DatosVivienda
    conyuge: DatosConyugeSection
    hijos: list[DatosHijo] = []


class RespuestaTramite(BaseModel):
    numeroTramite: str
    estado: str
    mensaje: str


class ErrorResponse(BaseModel):
    detalle: str
    paso: str | None = None


class TramiteItem(BaseModel):
    numeroTramite: str
    tipo: str
    estado: str
    fechaCreacion: datetime


class FraseFirmaResponse(BaseModel):
    frase: str
    tramite_id: str


class FirmaResponse(BaseModel):
    estado: str
    mensaje: str


class VerificacionFirmaResponse(BaseModel):
    coincide: bool
    similitud: float
    mensaje: str
