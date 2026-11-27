"""
Aula SAMA — escenas animadas (Manim Community 0.19 + Manim Slides).

Render (desde esta carpeta):
    manim-slides render -qm aula_sama.py Portada Arquitectura      # 720p30; -qh para 1080p60
    python build_deck.py

Solo texto con Pango (Text): no se usa LaTeX, así que no hace falta instalarlo.
"""
import random

from manim import *
from manim_slides import Slide as _Slide


class Slide(_Slide):
    skip_reversing = True  # no se usan videos en reversa (acelera el render)


# ---------- Identidad visual (la misma plantilla de la presentación) ----------
NAVY = "#000066"
CYAN = "#009EE2"
LIGHT = "#76D6FF"
PALE = "#E5F5FC"
GRAY = "#A6A6A6"
SOFT = "#EFEFEF"
INK = "#1A2431"
MUTED = "#5B6472"
ALERT = "#C62828"  # solo para marcar lo que el guardrail borra (estado, no serie)
FONT = "Liberation Sans"  # métrica idéntica a Arial

config.background_color = WHITE


def T(s, size=24, color=INK, bold=False, italic=False, **kw):
    return Text(s, font=FONT, font_size=size, color=color,
                weight=BOLD if bold else NORMAL, slant=ITALIC if italic else NORMAL, **kw)


_NO_DESC = set("ABCDEFGHIJKLMNOPRSTUVWXYZÁÉÍÓÚÑabcdehiklmnorstuvwxzáéíóúñ0123456789")


def baseline_glyph(t, s):
    """Primer glifo sin trazo descendente: su base es la línea base del texto (Text no la expone)."""
    chars = [c for c in s if not c.isspace()]
    return next((g for g, c in zip(t, chars, strict=False) if c in _NO_DESC), t)


def center_on_baseline(t, s, box):
    """Centra un texto en una caja según la altura de sus mayúsculas, no según su caja completa."""
    t.move_to(box)
    g = baseline_glyph(t, s)
    t.shift(UP * (box.get_center()[1] - g.get_center()[1]))
    return t


def fit(mob, max_w):
    if mob.width > max_w:
        mob.scale_to_fit_width(max_w)
    return mob


def band(label="Aula SAMA"):
    rect = Rectangle(width=8.7, height=0.5, fill_color=CYAN, fill_opacity=1, stroke_width=0).to_corner(UL, buff=0)
    txt = T(label, 18, WHITE, bold=True).move_to(rect).align_to(rect, LEFT).shift(RIGHT * 0.25)
    return VGroup(rect, txt)


def logo(white=False, width=1.55):
    m = SVGMobject("assets/logo_white.svg" if white else "assets/logo_navy.svg")
    m.scale_to_fit_width(width).to_corner(UR, buff=0.45)
    return m.set_stroke(width=0).set_fill(WHITE if white else NAVY, opacity=1)


def title(s):
    return fit(T(s, 36, INK, bold=True), 10.4).to_corner(UL, buff=0.6).shift(DOWN * 0.35)


def card(lines, w, size=19, fill=PALE, color=INK, bold_first=False, h=None, buff=0.14):
    rows = VGroup(*[T(s, size, color, bold=bold_first and i == 0) for i, s in enumerate(lines)])
    rows.arrange(DOWN, aligned_edge=LEFT, buff=buff)
    fit(rows, w - 0.5)
    box = RoundedRectangle(width=w, height=h or rows.height + 0.4, corner_radius=0.12,
                           fill_color=fill, fill_opacity=1, stroke_width=0)
    rows.move_to(box).align_to(box, LEFT).shift(RIGHT * 0.25)
    return VGroup(box, rows)


def check_mark(color=CYAN, s=0.32):
    return VMobject(stroke_color=color, stroke_width=7).set_points_as_corners(
        [LEFT * s * 0.5 + UP * 0.0, DOWN * s * 0.45, RIGHT * s * 0.8 + UP * s * 0.55])


def cross_mark(color=ALERT, s=0.26):
    return VGroup(Line(UL * s, DR * s, color=color, stroke_width=7), Line(UR * s, DL * s, color=color, stroke_width=7))


# =====================================================================
class Portada(Slide):
    """Montañas, quebrada y sensores de SAMA; el título entra y los sensores laten en bucle."""

    def construct(self):
        self.camera.background_color = ManimColor(NAVY)
        # Paisaje a la derecha: dos cordilleras y una quebrada que baja
        far = Polygon([0.2, -2.6, 0], [1.6, 0.6, 0], [2.6, -0.4, 0], [3.9, 1.5, 0], [5.4, -0.2, 0], [7.2, 1.0, 0],
                      [7.2, -2.6, 0], stroke_width=0, fill_color=LIGHT, fill_opacity=0.18)
        near = Polygon([0.6, -2.6, 0], [2.3, -0.5, 0], [3.3, -1.3, 0], [4.6, 0.2, 0], [6.0, -1.0, 0], [7.2, -0.3, 0],
                       [7.2, -2.6, 0], stroke_width=0, fill_color=LIGHT, fill_opacity=0.32)
        river = VMobject(stroke_color=CYAN, stroke_width=6).set_points_smoothly(
            [[4.6, 0.15, 0], [4.3, -0.6, 0], [4.9, -1.3, 0], [4.4, -2.0, 0], [4.8, -2.6, 0]])
        sensors = VGroup(*[Dot(p, radius=0.09, color=WHITE) for p in
                           ([2.3, -0.42, 0], [3.9, 1.58, 0], [4.45, -0.65, 0], [6.0, -0.92, 0])])
        land = VGroup(far, near).shift(RIGHT * 0.1)

        t1 = T("Aula SAMA", 64, WHITE, bold=True)
        t2 = T("La guardiana virtual", 30, LIGHT, bold=True)
        ttl = VGroup(t1, t2).arrange(DOWN, aligned_edge=LEFT, buff=0.25).to_edge(LEFT, buff=1.0).shift(UP * 1.1)
        sub = VGroup(
            T("Un asistente educativo que responde", 22, WHITE, italic=True),
            T("con el material de SAMA y cita sus fuentes", 22, WHITE, italic=True),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        frame = SurroundingRectangle(sub, color=LIGHT, stroke_width=1.2, buff=0.22, corner_radius=0.04)
        subg = VGroup(frame, sub).next_to(ttl, DOWN, buff=0.6, aligned_edge=LEFT)
        when = T("Avance del proyecto · noviembre de 2026", 20, LIGHT).to_corner(DL, buff=0.6)
        lg = logo(white=True)

        self.play(FadeIn(land, shift=UP * 0.3), run_time=1.2)
        self.play(Create(river), run_time=1.0)
        self.play(LaggedStart(*[GrowFromCenter(s) for s in sensors], lag_ratio=0.2), run_time=0.8)
        self.play(Write(t1), run_time=1.2)
        self.play(FadeIn(t2, shift=UP * 0.2), FadeIn(subg, shift=UP * 0.2), FadeIn(when), FadeIn(lg), run_time=1)

        self.next_slide(loop=True)
        ripples = VGroup(*[Circle(radius=0.1, stroke_color=WHITE, stroke_width=3).move_to(s) for s in sensors])
        self.play(LaggedStart(*[r.animate(rate_func=linear).scale(6).set_stroke(opacity=0) for r in ripples],
                              lag_ratio=0.25), run_time=2.4)
        self.remove(ripples)
        self.play(ShowPassingFlash(river.copy().set_stroke(WHITE, 8), time_width=0.5), run_time=1.4)


# =====================================================================
STAGES = ["Pregunta", "Clasificar", "Buscar", "Reordenar", "¿Evidencia?", "Redactar", "Revisar", "Respuesta"]
WORK_TOP = 0.95  # el área de trabajo va debajo de la fila de etapas


class Arquitectura(Slide):
    """Recorrido de una pregunta real por el RAG de Aula SAMA, etapa por etapa."""

    def construct(self):
        random.seed(7)
        self.add(band("Cómo funciona"), logo())
        ttl = title("¿Cómo responde la guardiana?")
        self.play(FadeIn(ttl, shift=RIGHT * 0.3))

        # ---- Fila de etapas (se ilumina la etapa actual) ----
        chips = VGroup()
        for s in STAGES:
            box = RoundedRectangle(width=1.48, height=0.56, corner_radius=0.12, fill_color=SOFT,
                                   fill_opacity=1, stroke_width=0)
            chips.add(VGroup(box, center_on_baseline(fit(T(s, 16, MUTED, bold=True), 1.32), s, box)))
        chips.arrange(RIGHT, buff=0.24).move_to(UP * 1.75)
        rail = Line(chips[0].get_center(), chips[-1].get_center(), stroke_color=GRAY, stroke_width=2)
        self.play(Create(rail), LaggedStart(*[FadeIn(c, shift=DOWN * 0.15) for c in chips], lag_ratio=0.06),
                  run_time=1.2)
        self.bring_to_front(chips)

        def go(i):
            anims = [chips[i][0].animate.set_fill(CYAN), chips[i][1].animate.set_color(WHITE)]
            if i:
                anims += [chips[i - 1][0].animate.set_fill(PALE), chips[i - 1][1].animate.set_color(NAVY)]
            return anims

        work = VGroup()

        def clear():
            nonlocal work
            out = FadeOut(work, shift=LEFT * 0.3) if len(work) else Wait(0.01)
            work = VGroup()
            return out

        # ---- 0. Pregunta ----
        q = card(["«¿Qué es una avenida torrencial?»"], 7.6, size=30, fill=PALE, color=NAVY)
        q.move_to(DOWN * 1.1)
        who = T("Una persona escribe en el chat de Aula SAMA", 20, MUTED, italic=True).next_to(q, DOWN, buff=0.3)
        work.add(q, who)
        self.play(*go(0), FadeIn(q, shift=UP * 0.3), FadeIn(who), run_time=1)
        self.next_slide()

        # ---- 1. Clasificar ----
        self.play(*go(1), FadeOut(who), q.animate.scale(0.55).move_to([-5.0, -1.2, 0]), run_time=1)
        work.remove(who)
        clf = card(["Claude clasifica", "la pregunta"], 2.6, size=20, fill=NAVY, color=WHITE, bold_first=True)
        clf.move_to([-1.75, -1.2, 0])
        a0 = Arrow(q.get_right(), clf.get_left(), buff=0.1, color=GRAY, stroke_width=3)
        opts = VGroup(
            card(["Emergencia", "Mensaje fijo con la línea 123"], 4.7, size=18, fill=SOFT, bold_first=True),
            card(["Estado actual, saludo o fuera de tema", "Respuesta breve o remisión a canales oficiales"],
                 4.7, size=18, fill=SOFT, bold_first=True),
            card(["Pregunta educativa", "Se busca en el material"], 4.7, size=18, fill=PALE, color=NAVY,
                 bold_first=True),
        ).arrange(DOWN, buff=0.22).move_to([3.5, -1.2, 0])
        arrows = VGroup(*[Arrow(clf.get_right(), o.get_left(), buff=0.1, color=GRAY, stroke_width=3) for o in opts])
        note = T("Las emergencias evidentes se detectan por palabras clave, sin esperar al modelo", 17, MUTED,
                 italic=True).move_to([0.8, -3.45, 0])
        work.add(clf, a0, opts, arrows, note)
        self.play(GrowArrow(a0), FadeIn(clf), run_time=0.7)
        self.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.2),
                  LaggedStart(*[FadeIn(o, shift=RIGHT * 0.2) for o in opts], lag_ratio=0.2), run_time=1.2)
        self.play(FadeIn(note))
        self.play(arrows[2].animate.set_color(CYAN).set_stroke(width=6), opts[2][0].animate.set_stroke(CYAN, 3),
                  run_time=0.8)
        self.next_slide()

        # ---- 2. Buscar ----
        self.play(clear(), *go(2), run_time=0.8)
        cols, rows_n, side, gap = 24, 22, 0.1, 0.035
        lib = VGroup(*[Square(side, fill_color=SOFT, fill_opacity=1, stroke_width=0) for _ in range(cols * rows_n)])
        lib.arrange_in_grid(rows_n, cols, buff=gap).move_to([-4.4, -1.15, 0])
        lib_lbl = T("528 fragmentos del material", 18, INK, bold=True).next_to(lib, DOWN, buff=0.2)
        lenses = VGroup(
            card(["Por significado", "Voyage · voyage-4"], 3.1, size=18, fill=CYAN, color=WHITE, bold_first=True),
            card(["Por palabras exactas", "BM25 en español"], 3.1, size=18, fill=NAVY, color=WHITE, bold_first=True),
        ).arrange(DOWN, buff=0.45).move_to([0.25, -1.15, 0])
        idx = random.sample(range(len(lib)), 38)
        dense, sparse = idx[:25], idx[13:]
        work.add(lib, lib_lbl, lenses)
        self.play(LaggedStart(*[FadeIn(s) for s in lib], lag_ratio=0.0015), FadeIn(lib_lbl), run_time=1.2)
        self.play(FadeIn(lenses[0], shift=LEFT * 0.2))
        self.play(*[lib[i].animate.set_fill(CYAN) for i in dense], run_time=0.8)
        self.play(FadeIn(lenses[1], shift=LEFT * 0.2))
        self.play(*[lib[i].animate.set_fill(NAVY) for i in sparse[12:]],
                  *[lib[i].animate.set_stroke(NAVY, 2.5) for i in sparse[:12]], run_time=0.8)
        picked = [lib[i].copy() for i in (sparse[:12] + dense[:13])]
        grid = VGroup(*[Square(0.26, stroke_width=0) for _ in range(25)]).arrange_in_grid(5, 5, buff=0.08)
        grid.move_to([4.6, -0.9, 0])
        cand_lbl = VGroup(T("Fusión RRF", 18, MUTED, italic=True), T("25 candidatos", 20, INK, bold=True))
        cand_lbl.arrange(DOWN, buff=0.08).next_to(grid, DOWN, buff=0.3)
        fuse = Arrow(lenses.get_right(), grid.get_left(), buff=0.25, color=GRAY, stroke_width=3)
        work.add(fuse, cand_lbl, *picked)
        self.play(GrowArrow(fuse), run_time=0.5)
        self.play(*[p.animate.scale(2.6).move_to(g).set_stroke(width=0) for p, g in zip(picked, grid, strict=True)],
                  FadeIn(cand_lbl), run_time=1.4)
        self.next_slide()

        # ---- 3. Reordenar ----
        self.play(clear(), *go(3), run_time=0.8)
        scores = [0.94, 0.91, 0.88, 0.83, 0.79, 0.77] + sorted((random.uniform(0.15, 0.7) for _ in range(19)),
                                                                 reverse=True)
        order = list(range(25))
        random.shuffle(order)  # orden en que llegan de la búsqueda
        x0, row, top = -5.6, 0.155, 0.55
        bars = []
        for slot, k in enumerate(order):
            b = Rectangle(width=scores[k] * 5.2, height=0.1, fill_color=GRAY, fill_opacity=1, stroke_width=0)
            b.move_to([x0 + b.width / 2, top - slot * row, 0])
            bars.append(b)
        bars_g = VGroup(*bars)
        rr = card(["Voyage rerank-3 lee cada fragmento", "junto a la pregunta y le da un puntaje"], 4.9, size=19,
                  fill=PALE, color=NAVY).move_to([3.6, -0.6, 0])
        keep = T("Quedan los 6 más pertinentes", 22, INK, bold=True).next_to(rr, DOWN, buff=0.45)
        work.add(bars_g, rr, keep)
        self.play(LaggedStart(*[GrowFromEdge(b, LEFT) for b in bars], lag_ratio=0.03), FadeIn(rr), run_time=1.2)
        anims = []
        for slot, k in enumerate(order):
            target = [x0 + bars[slot].width / 2, top - k * row, 0]
            anims.append(bars[slot].animate.move_to(target).set_fill(CYAN if k < 6 else GRAY,
                                                                      opacity=1 if k < 6 else 0.35))
        self.play(*anims, run_time=1.6)
        self.play(FadeIn(keep, shift=UP * 0.2))
        self.next_slide()

        # ---- 4. ¿Evidencia suficiente? ----
        self.play(clear(), *go(4), run_time=0.8)
        L, ax_y, x_left = 7.0, -3.05, -5.4
        def X(v):
            return x_left + v * L
        axis = Line([X(0), ax_y, 0], [X(1), ax_y, 0], stroke_color=GRAY, stroke_width=2)
        ticks = VGroup(*[VGroup(Line([X(v), ax_y, 0], [X(v), ax_y - 0.1, 0], stroke_color=GRAY, stroke_width=2),
                                T(lbl, 16, MUTED).move_to([X(v), ax_y - 0.32, 0]))
                         for v, lbl in ((0, "0"), (0.5, "0,5"), (0.75, "0,75"), (1, "1"))])
        top6 = VGroup()
        for i, s in enumerate(scores[:6]):
            b = Rectangle(width=s * L, height=0.32, fill_color=CYAN, fill_opacity=1, stroke_width=0)
            b.move_to([X(0) + b.width / 2, 0.45 - i * 0.55, 0])
            top6.add(b)
        thr = DashedLine([X(0.75), 0.85, 0], [X(0.75), ax_y, 0], dash_length=0.12, stroke_color=NAVY, stroke_width=3)
        thr_lbl = T("Umbral: el mejor debe llegar a 0,75", 17, NAVY, bold=True).next_to(thr, UP, buff=0.1)
        verdict = VGroup(check_mark(), T("Hay evidencia: se responde", 22, INK, bold=True)).arrange(RIGHT, buff=0.2)
        verdict.move_to([4.25, 0.1, 0])
        else_ = card(["Si ninguno llega, la guardiana no inventa:", "dice que no tiene una fuente y orienta",
                      "hacia los canales oficiales"], 4.6, size=17, fill=SOFT, color=INK).move_to([4.25, -1.6, 0])
        work.add(axis, ticks, top6, thr, thr_lbl, verdict, else_)
        self.play(Create(axis), FadeIn(ticks), run_time=0.6)
        self.play(LaggedStart(*[GrowFromEdge(b, LEFT) for b in top6], lag_ratio=0.12), run_time=1.2)
        self.play(Create(thr), FadeIn(thr_lbl), run_time=0.8)
        self.play(Indicate(top6[0], color=NAVY, scale_factor=1.04), FadeIn(verdict, shift=LEFT * 0.2), run_time=0.9)
        self.play(FadeIn(else_, shift=UP * 0.2))
        self.next_slide()

        # ---- 5. Redactar con citas ----
        self.play(clear(), *go(5), run_time=0.8)
        frags = VGroup(
            card(["[1] Contenido ampliado: crecientes", "«agua mezclada con lodo, rocas y troncos»"], 5.1, size=16),
            card(["[2] Contenido ampliado: crecientes", "«puede mover piedras del tamaño de un carro»"], 5.1, size=16),
            card(["[3] Contenido ampliado: crecientes", "«la gente la llama avalancha o borrasca»"], 5.1, size=16),
        ).arrange(DOWN, buff=0.22).move_to([-3.85, -1.15, 0])
        ans_lines = [
            ("Una avenida torrencial es una creciente muy rápida", ""),
            ("en la que el agua baja con lodo, rocas y troncos.", "[1]"),
            ("Por su peso puede arrastrar piedras muy grandes.", "[2]"),
            ("En muchas regiones la llaman «avalancha».", "[3]"),
        ]
        ans = VGroup()
        for text, ref in ans_lines:
            line = VGroup(T(text, 19, INK))
            if ref:
                line.add(T(ref, 19, CYAN, bold=True))
            ans.add(line.arrange(RIGHT, buff=0.12))
        ans.arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        ans_box = RoundedRectangle(width=ans.width + 0.6, height=ans.height + 0.55, corner_radius=0.12, stroke_color=CYAN,
                                   stroke_width=2, fill_color=WHITE, fill_opacity=1)
        ans_box.move_to([3.05, -0.75, 0])
        ans.move_to(ans_box).align_to(ans_box, LEFT).shift(RIGHT * 0.25)
        cap = T("Claude recibe solo esos 6 fragmentos y cita cada frase", 18, MUTED, italic=True)
        cap.next_to(ans_box, DOWN, buff=0.3)
        work.add(frags, ans_box, ans, cap)
        self.play(LaggedStart(*[FadeIn(f, shift=RIGHT * 0.2) for f in frags], lag_ratio=0.15), run_time=1)
        self.play(Create(ans_box), run_time=0.5)
        for i, line in enumerate(ans):
            self.play(AddTextLetterByLetter(line[0]), run_time=0.9)
            if len(line) > 1:
                self.play(FadeIn(line[1], scale=1.4), Indicate(frags[i - 1][0], color=LIGHT), run_time=0.5)
        self.play(FadeIn(cap))
        self.next_slide()

        # ---- 6. Revisar (guardrails) ----
        self.play(*go(6), FadeOut(frags), FadeOut(cap), run_time=0.6)
        work.remove(frags, cap)
        bad = T("Para más información llame al 604 555 1234.", 19, INK)
        bad.next_to(ans, DOWN, aligned_edge=LEFT, buff=0.2)
        grow = ans_box.copy().stretch_to_fit_height(ans_box.height + 0.5).align_to(ans_box, UP)
        work.add(bad)
        self.play(Transform(ans_box, grow), FadeIn(bad), run_time=0.6)
        scan = Line(ans_box.get_corner(UL), ans_box.get_corner(UR), stroke_color=LIGHT, stroke_width=5)
        self.play(scan.animate.move_to(ans_box.get_bottom()), run_time=1.2, rate_func=linear)
        self.remove(scan)
        strike = Line(bad.get_left(), bad.get_right(), stroke_color=ALERT, stroke_width=4)
        why = VGroup(cross_mark(), T("Ese número no está en las fuentes: la frase se borra", 18, ALERT, bold=True))
        why.arrange(RIGHT, buff=0.2).next_to(ans_box, DOWN, buff=0.3)
        rules = card(["La revisión también borra:", "· teléfonos, cifras, enlaces o correos sin fuente",
                      "· «ya envié su solicitud» · garantías de seguridad",
                      "· afirmar el estado actual de una alerta"], 5.1, size=17, fill=SOFT, bold_first=True)
        rules.move_to([-3.85, -1.15, 0])
        work.add(strike, why, rules)
        self.play(bad.animate.set_color(ALERT), Create(strike), FadeIn(why, shift=UP * 0.2), run_time=0.8)
        self.play(FadeIn(rules, shift=RIGHT * 0.2))
        self.next_slide()

        # ---- 7. Respuesta ----
        self.play(*go(7), FadeOut(VGroup(bad, strike, why, rules)), run_time=0.7)
        work.remove(bad, strike, why, rules)
        self.play(Transform(ans_box, ans_box.copy().stretch_to_fit_height(ans.height + 0.55).align_to(ans_box, UP)),
                  run_time=0.5)
        final = VGroup(ans_box, ans)
        self.play(final.animate.move_to([0, -0.55, 0]), run_time=0.8)
        src_txt = ("[1] [2] [3] Aula SAMA – Contenido ampliado: crecientes súbitas, avenidas torrenciales "
                   "e inundaciones")
        src = VGroup(T("Fuentes", 16, INK, bold=True), T(src_txt, 15, MUTED)).arrange(RIGHT, buff=0.2)
        src[1].shift(UP * (baseline_glyph(src[0], "Fuentes").get_bottom()[1]
                           - baseline_glyph(src[1], src_txt).get_bottom()[1]))
        fit(src, 11).next_to(final, DOWN, buff=0.3)
        stats = T("Unos 10 segundos por respuesta · cada cita lleva al documento, la imagen o el minuto del video",
                  17, MUTED, italic=True)
        fit(stats, 11.5).next_to(src, DOWN, buff=0.35)
        work.add(src, stats)
        self.play(FadeIn(src, shift=UP * 0.2), FadeIn(stats), run_time=0.8)

        self.next_slide(loop=True)
        self.play(ShowPassingFlash(rail.copy().set_stroke(CYAN, 7), time_width=0.4), run_time=1.6)
        self.play(Indicate(chips[-1], color=NAVY, scale_factor=1.08), run_time=0.8)
