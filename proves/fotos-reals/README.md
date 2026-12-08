# Prova de lectura amb fotos reals d'un full (resultats i pròxim control)

Fotos reals d'un full d'hospital (neta, doblegada, arrugada i ratllada) i 200 variants fetes a partir
d'elles. **Les fotos tenen dades d'un pacient real: ni les fotos, ni les variants, ni els valors esperats van a git.**
Aquí només hi ha les eines.

1. `python3 variants.py DIR 200 neta.jpg doblegada.jpg arrugada.jpg`: 200 fotos (girades 90/180, inclinades,
   perspectiva, desenfocades, mogudes, soroll, JPEG molt comprimit, fosques, clares, ombra, reflex, baixa resolució,
   gargots de bolígraf, tallades i combinacions) i `DIR/variants.json`.
2. `python3 ocr4.py DIR 1`: text de cada foto tal com és i girada 90/180/270 (RapidOCR sense classificador d'angle,
   com ML Kit, que no llegeix text cap per avall). Un sol procés: RapidOCR ja fa servir tots els nuclis.
3. `node llegeix.mjs src/app.html DIR res.json 2026-12-07`: el codi de lectura de l'app (tal com és a `src/app.html`)
   sobre cada foto, en l'ordre del mòbil (tal com és, 90, 270, 180).
4. `python3 avalua.py veritat.json res.json [res_abans.json]`: per camp, OK / BUIT (no llegit: la persona l'escriu) /
   MAL (un altre valor). `veritat.json` té el format descrit a `avalua.py` i es guarda fora de git.

Per comparar amb una versió anterior: `git show <commit>:src/app.html > /tmp/abans.html` i passar-la a `llegeix.mjs`.
