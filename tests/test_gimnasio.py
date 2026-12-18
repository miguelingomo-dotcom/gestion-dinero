"""Gimnasio: la categoría, el logo de Fitness Park, el pago con fechas explícitas (cada 28 días, en sábado), la nota
del pago y el recordatorio puntual del 12/11/2027."""
import re

import pytest
from playwright.sync_api import expect

import datos

CAT_GIMNASIO = "41b21c54013f81cebf64c26f112a28cb"
NOMBRE = "Fitness Park Murcia – La Noria"
EN_NOTION = "🏋️ " + NOMBRE
FECHAS = ["2027-02-13", "2027-03-13", "2027-04-10", "2027-05-08", "2027-06-05", "2027-07-03", "2027-07-31",
          "2027-08-28", "2027-09-25", "2027-10-23", "2027-11-20"]
RECORDATORIO = ("Fitness Park: si quieres darte de baja, manda el email a murcia-lanoria@fitnesspark.es antes del "
                "19/11/2027 (hacen falta 4 semanas de preaviso). Si no, el contrato se renueva solo a 27 € cada "
                "4 semanas, ya sin permanencia.")
NOTA = ("Contrato con renovación automática. Pasada la permanencia, se puede cancelar en cualquier momento con "
        "4 semanas de preaviso por email, sin penalización.")


def tarjeta(app):
    return app.page.locator(".sus-card-wrap", has=app.page.locator(".sus-name", has_text=NOMBRE))


def registrados(fechas):
    return lambda n: [datos.pago_registrado(n, EN_NOTION, f, 27) for f in fechas]


def con_aviso(app):
    expect(app.page.locator("#alertBanner")).to_have_class(re.compile(r"\bshow\b"))


def sin_aviso(app):
    app.avisos_listos()
    expect(app.page.locator("#alertBanner")).not_to_have_class(re.compile(r"\bshow\b"))


# ── La tarjeta antes de empezar ──
def test_antes_del_primer_cargo_sale_como_proximo(app):
    app.ir("registrar")
    t = tarjeta(app)
    expect(t).to_contain_text("0/11 cuotas")
    expect(t).to_contain_text("Pagado 0,00 € de 297,00 €")
    expect(t).to_contain_text("Próximo pago 13/02/2027")
    expect(t).to_contain_text("Fin de contrato 17/12/2027")
    expect(t.locator(".sus-meta")).to_have_text("Cada 28 días · Ibercaja")
    expect(t.locator(".sus-amount")).to_have_text("-27,00 €")
    expect(t.locator(".sus-btn")).to_be_disabled()
    expect(t.locator(".hoy-tag")).to_have_count(0)


def test_lleva_el_logo_de_fitness_park(app):
    app.ir("registrar")
    logo = tarjeta(app).locator(".sus-icon .kficha.logo img")
    expect(logo).to_have_count(1)
    assert logo.get_attribute("src").startswith("data:image/png;base64,")  # incluido en la app, no se pide fuera
    assert logo.evaluate("i=>i.complete&&i.naturalWidth") == 128


def test_va_tras_vinilos_y_antes_de_adidas(app):
    app.ir("registrar")
    nombres = [n.strip() for n in app.page.locator("#suscripList .sus-name").all_inner_texts()]
    i = nombres.index(NOMBRE)
    assert nombres[i - 1:i + 2] == ["Vinilos", NOMBRE, "Adidas Spezial"], nombres


# ── Su día: aviso, «Hoy», registrar ──
def test_el_primer_sabado_avisa_y_se_registra(abrir):
    app = abrir(hoy="2027-02-13")
    con_aviso(app)
    expect(app.page.locator("#alertItems")).to_have_text(NOMBRE + " · -27,00 €")
    app.ir("registrar")
    t = tarjeta(app)
    expect(t.locator(".hoy-tag")).to_have_count(1)
    expect(t.locator(".sus-btn")).to_be_enabled()
    t.locator(".sus-btn").click()
    expect(app.toast()).to_contain_text("registrada")
    w = app.escrituras("POST")[-1]["cuerpo"]["properties"]
    assert w["Nombre"]["title"][0]["text"]["content"] == EN_NOTION
    assert w["Gasto"]["number"] == 27
    assert w["Fecha"]["date"]["start"] == "2027-02-13"
    assert w["Cuenta"]["relation"][0]["id"] == datos.IBERCAJA
    assert w["Fuente de Gasto"]["relation"][0]["id"] == CAT_GIMNASIO
    expect(t).to_contain_text("1/11 cuotas")
    expect(t).to_contain_text("Próximo pago 13/03/2027")
    # Registrado: el aviso se retira al refrescar
    app.ir("inicio")
    sin_aviso(app)


@pytest.mark.parametrize("hoy", FECHAS)
def test_avisa_cada_sabado_de_cargo(abrir, hoy):
    # Con los cargos anteriores ya registrados, como si se hubieran pagado todos a tiempo
    anteriores = [f for f in FECHAS if f < hoy]
    app = abrir(hoy=hoy, mas=registrados(anteriores))
    con_aviso(app)
    expect(app.page.locator("#alertItems")).to_contain_text(NOMBRE)
    app.ir("registrar")
    t = tarjeta(app)
    expect(t).to_contain_text("%d/11 cuotas" % len(anteriores))
    expect(t.locator(".hoy-tag")).to_have_count(1)


@pytest.mark.parametrize("hoy", ["2027-02-12", "2027-02-14", "2027-03-05", "2027-03-12", "2027-04-13", "2027-07-13"])
def test_no_avisa_otros_dias(abrir, hoy):
    app = abrir(hoy=hoy)
    app.avisos_listos()
    expect(app.page.locator("#alertItems")).not_to_contain_text("Fitness Park")
    app.ir("registrar")
    expect(tarjeta(app).locator(".hoy-tag")).to_have_count(0)


def test_dos_cargos_en_julio(abrir):
    """El 03/07 registrado no cuenta como el del 31/07: cada cargo se mira desde el anterior, no por mes."""
    app = abrir(hoy="2027-07-31", mas=registrados(FECHAS[:6]))
    con_aviso(app)
    expect(app.page.locator("#alertItems")).to_contain_text(NOMBRE)


def test_tras_el_ultimo_cargo_desaparece(abrir):
    app = abrir(hoy="2027-11-20", mas=registrados(FECHAS))
    app.ir("registrar")
    expect(tarjeta(app)).to_have_count(0)
    expect(app.page.locator(".sus-card-wrap", has=app.page.locator(".sus-name", has_text="Claude Pro"))).to_be_visible()
    sin_aviso(app)


# ── Nota del pago ──
def test_la_nota_se_despliega_y_se_recoge(app):
    p = app.page
    app.ir("registrar")
    t = tarjeta(app)
    boton, nota = t.locator(".susc-nota-btn"), t.locator(".susc-nota")
    expect(boton).to_have_attribute("aria-expanded", "false")
    assert nota.evaluate("e=>e.getBoundingClientRect().height") < 1
    boton.click()
    expect(boton).to_have_attribute("aria-expanded", "true")
    expect(nota).to_contain_text("Domiciliación SEPA")
    expect(nota).to_contain_text(NOTA)
    p.wait_for_function("e=>e.getBoundingClientRect().height>30", arg=nota.element_handle())
    boton.click()
    expect(boton).to_have_attribute("aria-expanded", "false")
    p.wait_for_function("e=>e.getBoundingClientRect().height<1", arg=nota.element_handle())


def test_los_pagos_sin_nota_no_llevan_boton(app):
    app.ir("registrar")
    expect(app.page.locator("#suscripList .susc-nota-btn")).to_have_count(1)


# ── Recordatorio puntual ──
def test_recordatorio_el_viernes_12_11_2027(abrir):
    app = abrir(hoy="2027-11-12", mas=registrados(FECHAS[:10]))
    con_aviso(app)
    expect(app.page.locator("#alertBanner .alert-title")).to_have_text("Recordatorio")
    expect(app.page.locator("#alertItems")).to_have_text(RECORDATORIO)


@pytest.mark.parametrize("hoy", ["2027-11-11", "2027-11-13", "2026-11-12"])
def test_recordatorio_solo_ese_dia(abrir, hoy):
    app = abrir(hoy=hoy)
    app.avisos_listos()
    expect(app.page.locator("#alertItems")).not_to_contain_text("darte de baja")


# ── Categoría y comercio ──
def test_categoria_gimnasio_con_su_icono(app):
    p = app.page
    app.ir("registrar")
    cat = p.locator('#catGrid .cat-item[data-cat="%s"]' % CAT_GIMNASIO)
    expect(cat).to_contain_text("Gimnasio")
    assert cat.evaluate("e=>getComputedStyle(e.querySelector('.cat-circle')).color") == "rgb(92, 148, 13)"  # #5C940D


def test_fitness_park_sugiere_gimnasio_con_su_logo(app):
    p = app.page
    app.ir("registrar")
    p.locator("#inputName").fill("Fitness Park")
    expect(p.locator("#regSugerencia")).to_contain_text("Fitness Park · Gimnasio")
    expect(p.locator("#regSugerencia .kficha.logo")).to_have_count(1)
    assert p.locator("#catGrid .cat-item.selected").get_attribute("data-cat") == CAT_GIMNASIO


def test_movimiento_de_fitness_park_con_su_logo(abrir):
    app = abrir(mas=lambda n: datos.gasto(n, "Fitness Park matrícula", "2026-11-14", 20, cat=CAT_GIMNASIO))
    app.ir("movimientos")
    expect(app.fila_mov("Fitness Park").locator(".mov-icon .kficha.logo img")).to_have_count(1)
