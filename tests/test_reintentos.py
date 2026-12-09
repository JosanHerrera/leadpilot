# Pruebas de los reintentos automáticos (sin esperar de verdad: espera=0)
import pytest

from app.reintentos import con_reintentos, es_error_temporal


def test_distingue_errores_temporales_de_permanentes():
    assert es_error_temporal(Exception("503 UNAVAILABLE: high demand"))
    assert es_error_temporal(Exception("429 RESOURCE_EXHAUSTED"))
    assert not es_error_temporal(Exception("401 API key not valid"))


def test_reintenta_si_google_esta_saturado_y_acaba_bien():
    llamadas = []

    def funcion():
        llamadas.append(1)
        if len(llamadas) < 3:
            raise Exception("503 UNAVAILABLE")
        return "ok"

    assert con_reintentos(funcion, espera=0) == ("ok", 2)


def test_no_reintenta_un_error_permanente():
    llamadas = []

    def funcion():
        llamadas.append(1)
        raise Exception("401 API key not valid")

    with pytest.raises(Exception):
        con_reintentos(funcion, espera=0)
    assert len(llamadas) == 1  # falló al momento, sin esperar


def test_se_rinde_cuando_se_acaban_los_intentos():
    with pytest.raises(Exception):
        con_reintentos(lambda: (_ for _ in ()).throw(Exception("503 UNAVAILABLE")), intentos=3, espera=0)
