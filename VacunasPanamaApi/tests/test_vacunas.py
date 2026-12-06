import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import regional

client = TestClient(app)


def test_listar_todos():
    r = client.get("/vacunas")
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["total"] == len(cuerpo["registros"]) > 0
    assert cuerpo["metadata"]["indicador"] == "SH.IMM.MEAS"


def test_filtro_por_rango():
    r = client.get("/vacunas", params={"desde": 2000, "hasta": 2005})
    assert [x["anio"] for x in r.json()["registros"]] == [2000, 2001, 2002, 2003, 2004, 2005]


def test_rango_invalido():
    assert client.get("/vacunas", params={"desde": 2010, "hasta": 2000}).status_code == 422


def test_anio_existente():
    r = client.get("/vacunas/2001")
    assert r.status_code == 200
    assert r.json() == {"anio": 2001, "cobertura_sarampion": 95.0}


def test_anio_inexistente():
    assert client.get("/vacunas/1900").status_code == 404


def test_anio_no_numerico():
    assert client.get("/vacunas/abc").status_code == 422


@pytest.mark.parametrize("nombre", ["Chiriquí", "chiriqui", "CHIRIQUI"])
def test_provincia_acepta_variantes(nombre):
    r = client.get(f"/vacunas/provincia/{nombre}")
    assert r.status_code == 200
    assert r.json()["provincia"] == "Chiriquí"
    assert r.json()["simulado"] is True


def test_provincia_con_espacios():
    assert client.get("/vacunas/provincia/Los Santos").status_code == 200


def test_provincia_inexistente():
    assert client.get("/vacunas/provincia/narnia").status_code == 404


def test_provincia_filtra_por_anio():
    r = client.get("/vacunas/provincia/colon", params={"anio": 2010})
    assert r.status_code == 200
    assert r.json()["total"] == 1


def test_simulacion_determinista_y_acotada():
    a = regional.simular_cobertura("colon", 99.0, 2005)
    assert a == regional.simular_cobertura("colon", 99.0, 2005)
    assert 0 <= a <= 100


@pytest.mark.parametrize("metodo", ["post", "put", "patch", "delete"])
def test_solo_lectura(metodo):
    for ruta in ["/vacunas", "/vacunas/2001", "/vacunas/provincia/colon"]:
        assert getattr(client, metodo)(ruta).status_code == 405
