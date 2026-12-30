import asyncio
import json
import os
import textwrap
import edge_tts
from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips
from PIL import Image, ImageDraw, ImageFont

VOICE = "de-DE-KillianNeural"
W, H = 1080, 1920

ORT_FARBEN = {
    "wohnzimmer": (40, 35, 65),
    "schule": (55, 85, 110),
    "strasse": (30, 35, 45),
    "park": (45, 95, 60),
    "rathaus": (95, 70, 50),
    "marktplatz": (75, 55, 80),
}

def lade_font(groesse):
    kandidaten = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "arialbd.ttf",
        "DejaVuSans-Bold.ttf",
    ]
    for pfad in kandidaten:
        if os.path.exists(pfad):
            return ImageFont.truetype(pfad, groesse)
    return ImageFont.load_default()

async def erstelle_audio(text, datei):
    await edge_tts.Communicate(text, VOICE).save(datei)

def erstelle_bild(szene, datei):
    ort = szene["ort"]
    bg_pfad = f"assets/hintergruende/{ort}.png"

    if os.path.exists(bg_pfad):
        img = Image.open(bg_pfad).convert("RGB").resize((W, H))
    else:
        img = Image.new("RGB", (W, H), ORT_FARBEN.get(ort, (30, 30, 50)))

    draw = ImageDraw.Draw(img)

    figur_pfad = f"assets/figuren/{szene['figur']}_{szene['pose']}.png"
    if not os.path.exists(figur_pfad):
        figur_pfad = f"assets/figuren/{szene['figur']}.png"
    if os.path.exists(figur_pfad):
        figur = Image.open(figur_pfad).convert("RGBA")
        figur.thumbnail((620, 620))
        fx = (W - figur.width) // 2
        fy = H - figur.height - 220
        img.paste(figur, (fx, fy), figur)

    font_big = lade_font(68)
    font_small = lade_font(36)

    info = f"{ort.upper()} • {szene['figur']} ({szene['pose']})"
    draw.text((60, 110), info, fill=(220, 220, 255), font=font_small)

    zeilen = textwrap.wrap(szene["text"], width=22)
    y = int(H * 0.36)
    for zeile in zeilen:
        bbox = draw.textbbox((0, 0), zeile, font=font_big)
        x = (W - (bbox[2] - bbox[0])) // 2
        draw.text((x + 4, y + 4), zeile, fill=(0, 0, 0), font=font_big)
        draw.text((x, y), zeile, fill=(255, 255, 255), font=font_big)
        y += 92

    img.save(datei)

async def main():
    os.makedirs("temp", exist_ok=True)
    with open("skript.json", "r", encoding="utf-8") as f:
        daten = json.load(f)

    clips = []
    for i, szene in enumerate(daten["szenen"]):
        audio_path = f"temp/szene_{i}.mp3"
        img_path = f"temp/szene_{i}.png"

        await erstelle_audio(szene["text"], audio_path)
        erstelle_bild(szene, img_path)

        audio = AudioFileClip(audio_path)
        clip = ImageClip(img_path).set_duration(audio.duration + 0.25).set_audio(audio)
        clips.append(clip)

    final = concatenate_videoclips(clips, method="compose")
    final.write_videofile("fertig.mp4", fps=30, codec="libx264", audio_codec="aac")

if __name__ == "__main__":
    asyncio.run(main())