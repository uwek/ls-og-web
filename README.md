# ls-og-web

Sicherheitskopie der Logseq-OG-Web-App von <https://demo.logseq.com/>, gespiegelt am 3. Dezember 2026.

Die App ist ein reiner statischer Build und braucht kein Backend. Der Demo-Graph ist im JavaScript enthalten. Wer echte Daten nutzen will, öffnet über die File System Access API ein lokales Verzeichnis (Chrome oder Edge). Alles läuft im Browser.

**Live:** <https://uwek.github.io/ls-og-web/>

## Lokal starten

```bash
python3 -m http.server 8765
```

Danach <http://localhost:8765/> öffnen. Ein Webserver ist nötig, weil `file://` Web Worker und ES-Module blockiert.

## Neu spiegeln

```bash
python3 -I scripts/mirror.py .
```

Das Skript lädt `index.html`, alle Dateien aus `resources/` des Quell-Repos und die npm-Assets, die der Build kopiert (pdf.js, Excalidraw, KaTeX, Inter, Tabler-Icons …). Danach folgt es allen Pfaden, auf die JS- und CSS-Dateien verweisen.

## Hinweise

- `js/eventemitter3.umd.min.js` fehlt auch auf dem Original (404). Die App läuft trotzdem.
- Gegenüber dem Original gibt es zwei Änderungen:
  - In `404.html` steht `segmentCount = 1`, damit der SPA-Redirect unter dem GitHub-Pages-Unterpfad `/ls-og-web/` funktioniert.
  - `marketplace.html` ist entfernt. Die Seite rendert die README eines beliebigen GitHub-Repos aus `?repo=` ungefiltert per `innerHTML`. Das ist eine DOM-XSS-Lücke auf dem Origin, die auch auf demo.logseq.com besteht. Die Desktop-App ruft die Seite nur über `lsp://` auf, im Web wird sie nicht gebraucht.

  `scripts/mirror.py` überspringt `marketplace.html` und setzt den 404-Patch nach jedem Lauf wieder.
- Online-Funktionen wie Plugin-Marktplatz, YouTube-Einbettungen und Updates laden weiterhin externe Inhalte.

## Sicherheit

- Alle Projekte unter `uwek.github.io` teilen sich einen Origin, also auch IndexedDB und localStorage. Wer die Kopie produktiv nutzt, gibt ihr besser eine eigene (Sub-)Domain.
- Logseq führt `logseq/custom.js` aus dem geöffneten Graph-Ordner aus. Öffne nur Ordner, denen du vertraust.
- `scripts/mirror.py` schreibt nur innerhalb des Zielordners. Absolute Pfade, `..` und doppelt kodierte Pfade weist es ab.

## Lizenz

Logseq OG ist Open Source unter der GNU AGPL-3.0, siehe [LICENSE](LICENSE). Den Quellcode gibt es unter <https://github.com/logseq/og>. Dieses Repo ist ein Mirror des Builds, bis auf die oben genannten Änderungen unverändert, und kein offizielles Logseq-Projekt.
