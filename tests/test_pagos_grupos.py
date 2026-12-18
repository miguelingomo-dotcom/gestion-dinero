"""Google AI Pro (mensual, día 9, desde Revolut Compartida) y los grupos de pagos recurrentes en Registrar."""
import re

from playwright.sync_api import expect

import datos

COMPARTIDA = "38621c54013f818ead8be5ec81d47356"
EN_NOTION = "✨ Google AI Pro"
GRUPOS = [
    ("Coche", ["Letra Coche", "Revisiones Coche"]),
    ("IA", ["Claude Pro", "Google AI Pro"]),
    ("Suscripciones y otros", ["DAZN Basket", "DAZN Fútbol", "Spotify", "iCloud", "Mueble Ikea", "Vinilos",
                               "Fitness Park Murcia – La Noria", "Adidas Spezial",
                               "Hotel Dormio El Campello", "Bolso Regalo Lucía"]),
]


def tarjeta(app):
    return app.page.locator(".sus-card-wrap", has=app.page.locator(".sus-name", has_text="Google AI Pro"))


def test_tarjeta_de_google_ai_pro(app):
    app.ir("registrar")
    t = tarjeta(app)
    expect(t.locator(".sus-meta")).to_have_text("Día 9 · Revolut Compartida")
    expect(t.locator(".sus-amount")).to_have_text("-2,75 €")
    expect(t.locator(".sus-icon .kficha.marca svg")).to_have_count(1)  # logo de Google (Simple Icons)
    expect(t.locator(".susc-progress")).to_have_count(0)  # indefinido: sin cuotas
    expect(t.locator(".sus-btn")).to_be_enabled()


def test_registrar_google_ai_pro(abrir):
    app = abrir(hoy="2026-12-09")
    app.ir("registrar")
    tarjeta(app).locator(".sus-btn").click()
    expect(app.toast()).to_contain_text("Google AI Pro registrada")
    w = app.escrituras("POST")[-1]["cuerpo"]["properties"]
    assert w["Nombre"]["title"][0]["text"]["content"] == EN_NOTION
    assert w["Gasto"]["number"] == 2.75 and w["Fecha"]["date"]["start"] == "2026-12-09"
    assert w["Cuenta"]["relation"][0]["id"] == COMPARTIDA
    assert w["Fuente de Gasto"]["relation"][0]["id"] == datos.CAT_SUSCRIPCIONES


def test_el_9_12_2026_ya_esta_pagado_y_no_avisa(abrir):
    app = abrir(hoy="2026-12-09", mas=lambda n: datos.pago_registrado(n, EN_NOTION, "2026-12-09", 2.75))
    app.avisos_listos()
    expect(app.page.locator("#alertBanner")).not_to_have_class(re.compile(r"\bshow\b"))


def test_avisa_el_dia_9_si_no_esta_registrado(abrir):
    app = abrir(hoy="2026-12-09")
    expect(app.page.locator("#alertBanner")).to_have_class(re.compile(r"\bshow\b"))
    expect(app.page.locator("#alertItems")).to_have_text("Google AI Pro · -2,75 €")
    app.ir("registrar")
    expect(tarjeta(app).locator(".hoy-tag")).to_have_count(1)


def test_el_mes_siguiente_vuelve_a_avisar(abrir):
    app = abrir(hoy="2027-01-09", mas=lambda n: datos.pago_registrado(n, EN_NOTION, "2026-12-09", 2.75))
    expect(app.page.locator("#alertItems")).to_contain_text("Google AI Pro")


def test_pagos_agrupados_en_registrar(app):
    p = app.page
    app.ir("registrar")
    grupos = p.locator("#suscripList .susc-grupo")
    expect(grupos).to_have_count(len(GRUPOS))
    for i, (titulo, nombres) in enumerate(GRUPOS):
        g = grupos.nth(i)
        expect(g.locator(".susc-grupo-tit")).to_have_text(titulo)
        vistos = [n.split("Hoy")[0].strip() for n in g.locator(".sus-name").all_inner_texts()]
        assert vistos == nombres, (titulo, vistos)


def test_un_grupo_sin_pagos_no_sale(abrir):
    # Letra Coche: 3 cuotas iniciales + 21 desde el 05/05/2026; Revisiones: 12 desde el 05/12/2026
    fechas = ["%d-%02d-05" % (2026 + (m - 1) // 12, (m - 1) % 12 + 1) for m in range(5, 26)]
    assert len(fechas) == 21
    def mas(n):
        for f in fechas:
            datos.pago_registrado(n, "🚗 Letra Coche", f, 432.35)
        for f in ["2026-12-05"] + ["2027-%02d-05" % m for m in range(1, 12)]:
            datos.pago_registrado(n, "🔧 Revisiones Coche", f, 55)
    app = abrir(hoy="2028-01-06", mas=mas)
    app.ir("registrar")
    expect(app.page.locator(".sus-card-wrap", has=app.page.locator(".sus-name", has_text="Coche"))).to_have_count(0)
    expect(app.page.locator(".susc-grupo-tit", has_text="Coche")).to_have_count(0)
    expect(app.page.locator(".susc-grupo-tit").first).to_have_text("IA")


def test_gemini_y_google_ai_con_el_logo_de_google(app):
    p = app.page
    app.ir("registrar")
    for texto in ["Gemini", "google ai plus"]:
        p.locator("#inputName").fill(texto)
        expect(p.locator("#regSugerencia")).to_contain_text("Google · Suscripciones")
        expect(p.locator("#regSugerencia .kficha.marca svg")).to_have_count(1)
