import asyncio
import json
import random
import re
from urllib.parse import quote

import flet as ft
import flet_audio as fta
import requests

URL = "https://raw.githubusercontent.com/mohammedqasmkrem-maker/congenial-lamp/main/vocab.csv"
GOLD, CARD = "#D4AC0D", "#1E293B"
FALLBACK = [{"eng": "Letter", "ara": "رسالة / حرف", "lv": "سهل"}]
LV_COLOR = {"سهل": "#27ae60", "متوسط": "#e67e22", "صعب": "#e74c3c"}


def download_words():
    r = requests.get(URL, timeout=10)
    r.raise_for_status()
    r.encoding = "utf-8"
    data = []
    for line in r.text.splitlines():
        if " - " in line:
            p = line.split(" - ")
            eng = re.sub(r"[^a-zA-Z\s]", "", p[0]).strip()
            ara = p[1].strip()
            if eng and ara:
                lv = "سهل" if len(eng) <= 4 else "متوسط" if len(eng) <= 7 else "صعب"
                data.append({"eng": eng, "ara": ara, "lv": lv})
    return data


async def main(page: ft.Page):
    page.title = "Abt Academy Pro"
    page.rtl = True
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#0F172A"
    page.decoration = ft.BoxDecoration(
        image=ft.DecorationImage(src="https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?q=80&w=1200", fit=ft.BoxFit.COVER, opacity=0.35))
    prefs = ft.SharedPreferences()
    audio = fta.Audio(src="https://dict.youdao.com/dictvoice?audio=hello&type=2")
    body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=12,
                     horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    page.add(ft.SafeArea(content=body, expand=True))
    body.controls = [ft.Text("جاري تحميل الكلمات...", size=20)]
    page.update()

    async def load(key, default):
        try:
            value = await prefs.get(key)
            return default if value is None else json.loads(value)
        except Exception:
            return default

    async def save(key, value):
        await prefs.set("abt." + key, json.dumps(value, ensure_ascii=False))

    # نحمل من النت، وإذا ماكو نت نستخدم النسخة المحفوظة
    try:
        words = await asyncio.to_thread(download_words)
        if words:
            await save("words", words)
    except Exception:
        words = []
    words = words or await load("abt.words", FALLBACK)
    favs = await load("abt.favs", [])
    stats = await load("abt.stats", {"score": 0, "read": 0})

    async def speak(text):
        try:
            audio.src = f"https://dict.youdao.com/dictvoice?audio={quote(text)}&type=2"
            audio.update()
            await audio.play()
        except Exception:
            toast("تعذر تشغيل الصوت، تأكد من الإنترنت")

    def toast(msg):
        page.show_dialog(ft.SnackBar(ft.Text(msg)))

    def btn(text, on_click):
        return ft.Button(content=text, on_click=on_click, height=52)

    def title(text):
        return ft.Text(text, size=26, weight=ft.FontWeight.BOLD,
                       text_align=ft.TextAlign.CENTER, color=GOLD)

    def show(*controls, back=True):
        body.controls = ([btn("عودة للقاعة الرئيسية", lambda e: home())] if back else []) + list(controls)
        page.update()

    def word_card(w, fav_button=True):
        async def listen(e):
            await speak(w["eng"])
            stats["read"] += 1
            await save("stats", stats)

        async def toggle(e):
            if w in favs:
                favs.remove(w)
                toast("انحذفت من المفضلة")
            else:
                favs.append(w)
                toast("تمت الإضافة إلى المفضلة")
            await save("favs", favs)
            if not fav_button:
                favorites()

        return ft.Container(
            bgcolor=CARD, border_radius=16, padding=14,
            content=ft.Column([
                ft.Row([ft.Text(w["eng"], size=22, weight=ft.FontWeight.BOLD),
                        ft.Text(w["lv"], color=LV_COLOR.get(w["lv"]))],
                       alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Text(w["ara"], size=20, color=GOLD),
                ft.Row([ft.TextButton(content="استماع", on_click=listen),
                        ft.TextButton(content="المفضلة" if fav_button else "حذف", on_click=toggle)]),
            ]))

    def dua():
        show(title("فاتحة طلب العلم"),
             ft.Text("اللهم انفعني بما علمتني، وعلمني ما ينفعني، وزدني علماً.",
                     size=22, text_align=ft.TextAlign.CENTER),
             btn("بسم الله - دخول الأكاديمية", lambda e: home()), back=False)

    def home():
        progress = min(stats["read"] / len(words), 1)
        show(title("أكاديمية أبت الذكية"),
             ft.Text(f"المكتبة محملة بـ {len(words)} كلمة", text_align=ft.TextAlign.CENTER),
             ft.Text(f"نسبة الإنجاز: {progress * 100:.1f}%"),
             ft.ProgressBar(value=progress, color=GOLD),
             btn("القاموس", lambda e: dictionary()),
             btn("غرفة الاختبار", lambda e: quiz()),
             btn(f"الكلمات المفضلة ({len(favs)})", lambda e: favorites()),
             btn("الملف الشخصي", lambda e: profile()),
             btn("غرفة الاسترخاء", lambda e: relax()), back=False)

    def dictionary():
        state = {"page": 0, "level": "الكل"}
        results = ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        search = ft.TextField(label="بحث عن كلمة")
        level = ft.Dropdown(label="المستوى", value="الكل",
                            options=[ft.DropdownOption(key=x) for x in ["الكل", "سهل", "متوسط", "صعب"]])

        def fill():
            q = (search.value or "").strip().lower()
            found = [w for w in words
                     if state["level"] in ("الكل", w["lv"])
                     and (q in w["eng"].lower() or q in w["ara"])]
            total = max(1, (len(found) + 14) // 15)
            state["page"] = max(0, min(state["page"], total - 1))
            start = state["page"] * 15

            def move(step):
                state["page"] += step
                fill()
                page.update()

            results.controls = [word_card(w) for w in found[start:start + 15]] or [ft.Text("لا توجد نتائج")]
            results.controls.append(ft.Row([
                ft.TextButton(content="السابق", on_click=lambda e: move(-1)),
                ft.Text(f"{state['page'] + 1} / {total}"),
                ft.TextButton(content="التالي", on_click=lambda e: move(1)),
            ], alignment=ft.MainAxisAlignment.CENTER))

        def changed(e):
            state.update(page=0, level=level.value)
            fill()
            page.update()

        search.on_change = changed
        level.on_select = changed
        fill()
        show(title("القاموس"), level, search, results)

    def quiz():
        w = random.choice(words)
        answer = ft.TextField(label="الإجابة باللغة العربية")
        result = ft.Text(size=18)

        async def check(e):
            meanings = [m.strip() for m in re.split(r"[/،,-]", w["ara"])]
            if (answer.value or "").strip() in meanings:
                stats["score"] += 20
                await save("stats", stats)
                toast("إجابة صحيحة! +20 نقطة")
                quiz()
            else:
                result.value = f"إجابة خاطئة! المعنى الصحيح: {w['ara']}"
                result.color = "#e74c3c"
                page.update()

        async def listen(e):
            await speak(w["eng"])

        show(title(f"ما معنى: {w['eng']}؟"), answer, btn("تحقق", check),
             btn("استماع للنطق", listen), btn("سؤال آخر", lambda e: quiz()), result)

    def favorites():
        show(title("الكلمات المفضلة"),
             *([word_card(w, False) for w in favs] or [ft.Text("لم تقم بإضافة أي كلمات بعد.")]))

    def profile():
        s = stats["score"]
        rank = "مستكشف" if s < 500 else "فارس" if s < 1500 else "إمبراطور القمة"
        show(title(f"رتبتك: {rank}"),
             ft.Text(f"نقاط الاختبار: {s}", size=20),
             ft.Text(f"الكلمات المراجعة: {stats['read']}", size=20))

    def relax():
        async def video(e):
            await ft.UrlLauncher().launch_url("https://www.youtube.com/watch?v=0wt-HbRw_pw")

        show(title("غرفة الاسترخاء والتركيز"), btn("تشغيل الفيديو", video))

    dua()


ft.run(main)
