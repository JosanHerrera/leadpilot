# Pruebas automáticas de LeadPilot (no llaman a la IA, ni a HubSpot, ni a la base de datos)
from fastapi.testclient import TestClient
from app.config import config

from app.hubspot import COMERCIAL_GENERAL, COMERCIAL_SENIOR, elegir_comercial
from app.main import app, registrar_coste
from app.models import Lead

# Un "cliente de pruebas": hace peticiones a la API sin tener que encenderla
cliente = TestClient(app)

LEAD_VALIDO = {
    "nombre": "Laura Martín",
    "email": "laura.martin@logisticasur.es",
    "empresa": "Logística Sur S.L.",
    "mensaje": "Queremos migrar nuestros servidores a la nube.",
    "origen": "formulario",
}


# ---------- La API está viva ----------

def test_health_check_responde_200():
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"mensaje": "LeadPilot API funcionando"}


# ---------- La API rechaza datos malos ----------

def test_rechaza_email_invalido():
    datos = {**LEAD_VALIDO, "email": "laura@"}
    respuesta = cliente.post("/leads", json=datos)
    assert respuesta.status_code == 422


def test_rechaza_origen_invalido():
    datos = {**LEAD_VALIDO, "origen": "whatsapp"}
    respuesta = cliente.post("/leads", json=datos)
    assert respuesta.status_code == 422


def test_rechaza_mensaje_demasiado_corto():
    datos = {**LEAD_VALIDO, "mensaje": "hola"}
    respuesta = cliente.post("/leads", json=datos)
    assert respuesta.status_code == 422


# ---------- Lead routing ----------

def test_lead_caliente_va_al_comercial_senior():
    assert elegir_comercial(85) == COMERCIAL_SENIOR


def test_nota_70_justa_va_al_comercial_senior():
    assert elegir_comercial(70) == COMERCIAL_SENIOR


def test_lead_templado_va_al_comercial_general():
    assert elegir_comercial(69) == COMERCIAL_GENERAL


def test_lead_sin_nota_va_al_comercial_general():
    assert elegir_comercial(None) == COMERCIAL_GENERAL


# ---------- Coste de la IA ----------

def test_calculo_del_coste_de_la_ia():
    lead = Lead()
    uso = {"gemini": {"input_tokens": 1_000_000, "output_tokens": 1_000_000}}
    registrar_coste(lead, uso)
    assert lead.tokens_entrada == 1_000_000
    assert lead.tokens_salida == 1_000_000
    # 1 millón de entrada (0,25 $) + 1 millón de salida (1,50 $) = 1,75 $
    assert lead.coste_ia_usd == 1.75

    

# ---------- Seguridad ----------

def test_endpoints_privados_exigen_clave(monkeypatch):
    monkeypatch.setattr(config, "api_key", "clave-de-prueba")
    # Sin llave
    assert cliente.get("/leads").status_code == 401
    # Con una llave equivocada
    assert cliente.get("/leads", headers={"X-API-Key": "mala"}).status_code == 401
    assert cliente.post("/leads/1/aprobar", headers={"X-API-Key": "mala"}).status_code == 401


def test_health_check_sigue_siendo_publico_con_clave(monkeypatch):
    monkeypatch.setattr(config, "api_key", "clave-de-prueba")
    assert cliente.get("/").status_code == 200