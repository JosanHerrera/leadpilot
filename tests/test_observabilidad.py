# Pruebas de la observabilidad (Langfuse): protección de datos personales
from app.observabilidad import config_agente, ocultar_emails


def test_oculta_email_en_texto():
    texto = "Cliente: laura.martin@guadalquivir.es pide precios"
    assert ocultar_emails(data=texto) == "Cliente: la•••@guadalquivir.es pide precios"


def test_oculta_email_dentro_de_diccionarios_y_listas():
    datos = {"email": "pepe@empresa.es", "otros": ["ana.ruiz@correo.com", 42]}
    assert ocultar_emails(data=datos) == {"email": "pe•••@empresa.es", "otros": ["an•••@correo.com", 42]}


def test_sin_claves_langfuse_no_se_activa(monkeypatch):
    # En GitHub Actions no hay claves de Langfuse: el agente debe funcionar sin él
    monkeypatch.setattr("app.config.config.langfuse_public_key", "")
    assert config_agente("lead_1", ["prueba"]) == {}
