"""Hotel Dormio El Campello y Bolso Regalo Lucía: 3 cuotas el día 18 desde Ibercaja, como Adidas Spezial.
El nombre del movimiento en Notion es exactamente «emoji nombre»: un widget de iOS casa los pagos por él."""
import re

import pytest
from playwright.sync_api import expect

import datos

FECHAS = ["2026-12-18", "2027-01-18", "2027-02-18"]
PLANES = {
    "hotel": dict(nombre="Hotel Dormio El Campello", notion="🏨 Hotel Dormio El Campello",
                  importes=[44.79, 44.79, 44.78], total="134,36 €", cat="31621c54013f8130bd2cc319b0ce9659"),
    "bolso": dict(nombre="Bolso Regalo Lucía", notion="👜 Bolso Regalo Lucía",
                  importes=[25, 25, 25], total="75,00 €", cat="31621c54013f81ea817fc057c3152193"),
}


def euros(x):
    return ("%.2f" % x).replace(".", ",") + " €"


def tarjeta(app, plan):
    return app.page.locator(".sus-card-wrap", has=app.page.locator(".sus-name", has_text=plan["nombre"]))


def registrados(plan, n_cuotas):
    return lambda n: [datos.pago_registrado(n, plan["notion"], f, i)
                      for f, i in list(zip(FECHAS, plan["importes"]))[:n_cuotas]]


@pytest.mark.parametrize("clave", PLANES)
def test_antes_de_la_primera_cuota(app, clave):
    plan = PLANES[clave]
    app.ir("registrar")
    t = tarjeta(app, plan)
    expect(t).to_contain_text("0/3 cuotas")
    expect(t).to_contain_text("Pagado 0,00 € de " + plan["total"])
    expect(t).to_contain_text("Próximo pago 18/12/2026")
    expect(t).to_contain_text("Vence feb 2027")
    expect(t.locator(".sus-meta")).to_have_text("Día 18 · Ibercaja")
    expect(t.locator(".sus-amount")).to_have_text("-" + euros(plan["importes"][0]))
    expect(t.locator(".sus-btn")).to_be_disabled()
    # Sin logo de marca: la ficha de su categoría (Viajes / Regalos)
    expect(t.locator(".sus-icon .kficha.cat")).to_have_count(1)
    expect(t.locator(".sus-icon .kficha.marca, .sus-icon .kficha.logo")).to_have_count(0)


def test_van_al_final_de_suscripciones_y_otros(app):
    app.ir("registrar")
    grupo = app.page.locator(".susc-grupo", has=app.page.locator(".susc-grupo-tit", has_text="Suscripciones y otros"))
    nombres = [n.strip() for n in grupo.locator(".sus-name").all_inner_texts()]
    assert nombres[-3:] == ["Adidas Spezial", "Hotel Dormio El Campello", "Bolso Regalo Lucía"], nombres


@pytest.mark.parametrize("clave", PLANES)
def test_cada_cuota_con_su_importe_aviso_y_nombre_exacto(abrir, clave):
    plan = PLANES[clave]
    for k, (fecha, importe) in enumerate(zip(FECHAS, plan["importes"])):
        app = abrir(hoy=fecha, mas=registrados(plan, k))
        expect(app.page.locator("#alertBanner")).to_have_class(re.compile(r"\bshow\b"))
        expect(app.page.locator("#alertItems")).to_contain_text(plan["nombre"])
        app.ir("registrar")
        t = tarjeta(app, plan)
        expect(t).to_contain_text("%d/3 cuotas" % k)
        expect(t.locator(".sus-amount")).to_have_text("-" + euros(importe))
        expect(t.locator(".hoy-tag")).to_have_count(1)
        t.locator(".sus-btn").click()
        expect(app.toast()).to_contain_text(plan["nombre"] + " registrada")
        w = app.escrituras("POST")[-1]["cuerpo"]["properties"]
        assert w["Nombre"]["title"][0]["text"]["content"] == plan["notion"]
        assert w["Gasto"]["number"] == importe and w["Fecha"]["date"]["start"] == fecha
        assert w["Cuenta"]["relation"][0]["id"] == datos.IBERCAJA
        assert w["Fuente de Gasto"]["relation"][0]["id"] == plan["cat"]
        expect(t).to_contain_text("%d/3 cuotas" % (k + 1))
        app.page.close()


def test_el_aviso_del_18_suma_los_dos(abrir):
    app = abrir(hoy="2026-12-18")
    expect(app.page.locator("#alertItems")).to_have_text("Hotel Dormio El Campello, Bolso Regalo Lucía · -69,79 €")


@pytest.mark.parametrize("clave", PLANES)
def test_sin_aviso_si_la_cuota_del_mes_ya_esta(abrir, clave):
    plan = PLANES[clave]
    app = abrir(hoy="2027-01-18", mas=registrados(plan, 2))
    app.avisos_listos()
    expect(app.page.locator("#alertItems")).not_to_contain_text(plan["nombre"])


@pytest.mark.parametrize("clave", PLANES)
def test_tras_la_tercera_cuota_desaparece(abrir, clave):
    plan = PLANES[clave]
    for hoy in ["2027-02-18", "2027-03-18"]:
        app = abrir(hoy=hoy, mas=registrados(plan, 3))
        app.avisos_listos()
        expect(app.page.locator("#alertItems")).not_to_contain_text(plan["nombre"])
        app.ir("registrar")
        expect(tarjeta(app, plan)).to_have_count(0)
        app.page.close()
