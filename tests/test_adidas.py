"""Adidas Spezial: 3 cuotas de importe distinto (24,16 · 24,17 · 24,16) el día 15, como Vinilos."""
import re

from playwright.sync_api import expect

import datos

CAT_ROPA = "31621c54013f816f89cfeb01f1c7e983"
NOMBRE = "Adidas Spezial"
EN_NOTION = "👕 " + NOMBRE
FECHAS = ["2026-12-15", "2027-01-15", "2027-02-15"]
IMPORTES = [24.16, 24.17, 24.16]


def tarjeta(app):
    return app.page.locator(".sus-card-wrap", has=app.page.locator(".sus-name", has_text=NOMBRE))


def registrados(n_cuotas):
    return lambda n: [datos.pago_registrado(n, EN_NOTION, f, i) for f, i in list(zip(FECHAS, IMPORTES))[:n_cuotas]]


def test_antes_de_la_primera_cuota(app):
    app.ir("registrar")
    t = tarjeta(app)
    expect(t).to_contain_text("0/3 cuotas")
    expect(t).to_contain_text("Pagado 0,00 € de 72,49 €")
    expect(t).to_contain_text("Próximo pago 15/12/2026")
    expect(t.locator(".sus-meta")).to_have_text("Día 15 · Ibercaja")
    expect(t.locator(".sus-amount")).to_have_text("-24,16 €")
    expect(t.locator(".sus-btn")).to_be_disabled()
    expect(t.locator(".sus-icon .kficha.marca svg")).to_have_count(1)  # logo de Adidas (Simple Icons)
    grupo = app.page.locator(".susc-grupo", has=app.page.locator(".susc-grupo-tit", has_text="Suscripciones y otros"))
    nombres = [n.strip() for n in grupo.locator(".sus-name").all_inner_texts()]
    assert nombres[nombres.index(NOMBRE) - 1] == "Fitness Park Murcia – La Noria", nombres


def test_cada_cuota_con_su_importe_aviso_y_registro(abrir):
    for k, (fecha, importe) in enumerate(zip(FECHAS, IMPORTES)):
        app = abrir(hoy=fecha, mas=registrados(k))
        expect(app.page.locator("#alertBanner")).to_have_class(re.compile(r"\bshow\b"))
        txt = "%.2f" % importe
        expect(app.page.locator("#alertItems")).to_contain_text("%s · -%s €" % (NOMBRE, txt.replace(".", ",")))
        app.ir("registrar")
        t = tarjeta(app)
        expect(t).to_contain_text("%d/3 cuotas" % k)
        expect(t.locator(".sus-amount")).to_have_text("-%s €" % txt.replace(".", ","))
        expect(t.locator(".hoy-tag")).to_have_count(1)
        t.locator(".sus-btn").click()
        expect(app.toast()).to_contain_text("Adidas Spezial registrada")
        w = app.escrituras("POST")[-1]["cuerpo"]["properties"]
        assert w["Nombre"]["title"][0]["text"]["content"] == EN_NOTION
        assert w["Gasto"]["number"] == importe and w["Fecha"]["date"]["start"] == fecha
        assert w["Cuenta"]["relation"][0]["id"] == datos.IBERCAJA
        assert w["Fuente de Gasto"]["relation"][0]["id"] == CAT_ROPA
        app.page.close()


def test_sin_aviso_si_la_cuota_del_mes_ya_esta(abrir):
    app = abrir(hoy="2027-01-15", mas=registrados(2))  # la de enero ya registrada
    app.avisos_listos()
    expect(app.page.locator("#alertItems")).not_to_contain_text(NOMBRE)


def test_tras_la_tercera_cuota_desaparece(abrir):
    for hoy in ["2027-02-15", "2027-03-15"]:
        app = abrir(hoy=hoy, mas=registrados(3))
        app.avisos_listos()
        expect(app.page.locator("#alertItems")).not_to_contain_text(NOMBRE)
        app.ir("registrar")
        expect(tarjeta(app)).to_have_count(0)
        expect(app.page.locator(".sus-name", has_text="Vinilos")).to_have_count(1)
        app.page.close()


def test_adidas_sugiere_ropa_con_su_logo(app):
    p = app.page
    app.ir("registrar")
    p.locator("#inputName").fill("zapatillas adidas")
    expect(p.locator("#regSugerencia")).to_contain_text("Adidas · Ropa")
    expect(p.locator("#regSugerencia .kficha.marca svg")).to_have_count(1)
    assert p.locator("#catGrid .cat-item.selected").get_attribute("data-cat") == CAT_ROPA
