# ls-og-web

Sicherheitskopie der Logseq-OG-Web-App von <https://demo.logseq.com/>, gespiegelt am 3. Dezember 2026.

Die App ist ein reiner statischer Build und braucht kein Backend. Der Demo-Graph ist im JavaScript enthalten. Wer echte Daten nutzen will, öffnet über die File System Access API ein lokales Verzeichnis (Chrome oder Edge). Alles läuft im Browser.

**Live:** <https://uwek.github.io/ls-og-web/>

## Lokal starten

```bash
python3 -m http.server 8765
```

Danach <http://localhost:8765/> öffnen. Ein Webserver ist nötig, weil `file://` Web Worker und ES-Module blockiert.

## Beispiel-Graph als Vorlage

`graph-example/` ist eine Vorlage für einen neuen Graphen:

| Datei | Inhalt |
|---|---|
| `logseq/config.edn` | Einstellungen: Journale an, Whiteboards und Karteikarten aus, Dateinamen im `:triple-lowbar`-Format, Journal-Titel `yyyy-MM-dd`, Standard-Abfragen „Aufgaben aus dem Journal“ (letzte 14 Tage) und „NEXT“ (nächste 7 Tage) |
| `logseq/custom.css` | Farbschema mit dunkler linker Sidebar (`--my01` … `--my05`), größere und hellere Schrift in der Sidebar |
| `pages/contents.md` | leere Inhaltsseite für die rechte Sidebar |

So nutzt du die Vorlage:

1. Kopiere den Ordner an einen beliebigen Ort, zum Beispiel `cp -R graph-example ~/Documents/mein-graph`.
2. Öffne die App in Chrome oder Edge und klicke oben links auf **Demo → Neuen Graphen hinzufügen**. Wähle dann den kopierten Ordner aus.
3. Den Ordner `journals/` legt Logseq beim ersten Start selbst an.

Arbeite nicht direkt in `graph-example/` im Repo, sonst landen deine Notizen beim nächsten Commit auf GitHub.

## Neu spiegeln

```bash
python3 -I scripts/mirror.py .
```

Das Skript lädt `index.html`, alle Dateien aus `resources/` des Quell-Repos und die npm-Assets, die der Build kopiert (pdf.js, Excalidraw, KaTeX, Inter, Tabler-Icons …). Danach folgt es allen Pfaden, auf die JS- und CSS-Dateien verweisen.

## Hinweise

- `js/eventemitter3.umd.min.js` fehlt auch auf dem Original (404). Die App läuft trotzdem.
- Gegenüber dem Original gibt es drei Änderungen:
  - In `404.html` steht `segmentCount = 1`, damit der SPA-Redirect unter dem GitHub-Pages-Unterpfad `/ls-og-web/` funktioniert.
  - `marketplace.html` ist entfernt. Die Seite rendert die README eines beliebigen GitHub-Repos aus `?repo=` ungefiltert per `innerHTML`. Das ist eine DOM-XSS-Lücke auf dem Origin, die auch auf demo.logseq.com besteht. Die Desktop-App ruft die Seite nur über `lsp://` auf, im Web wird sie nicht gebraucht.
  - In `js/main.js` gibt es keine Fremdladungen beim Start mehr. Das Tutorial-Video im Demo-Journal (alle 18 Sprachen) ist jetzt ein einfacher YouTube-Link statt einer Einbettung. Das Beispielbild in der Syntax-Hilfe kommt aus `img/logo.png` statt von `asset.logseq.com`.

  Alle Änderungen stehen in `scripts/patch.py`. `mirror.py` überspringt `marketplace.html` und wendet `patch.py` nach jedem Lauf automatisch an.
- Die App lädt beim Start nichts von außerhalb des Repos. Externe Inhalte kommen nur über Nutzeraktionen: Einbettungen in eigenen Notizen, Plugins und Marktplatz, Excalidraw-Bibliothek, Login und Sync sowie `:custom-css-url` / `:custom-js-url`.

## Hosting in einem anderen Verzeichnis

Die App läuft ohne Anpassung in jedem Verzeichnis. Dafür sorgen zwei Dinge, die schon im Original so sind:

- **Hash-Routing:** Seiten-Adressen stehen hinter dem `#`, zum Beispiel `…/ls-og-web/#/page/xyz`. Der Server bekommt immer nur das Verzeichnis zu sehen.
- **Relative Pfade:** Alle Dateien werden als `./js/…`, `./css/…` usw. geladen.

Anpassen musst du nur die Weiterleitung in `404.html`. `segmentCount` gibt an, wie viele Pfadteile die Weiterleitung beibehält, damit sie im Verzeichnis der App bleibt:

| Hosting | Beispiel | `segmentCount` |
|---|---|---|
| GitHub Project Pages (aktuell) | `https://uwek.github.io/ls-og-web/` | `1` |
| eigene Domain oder User-Site im Wurzelverzeichnis | `https://notes.example.org/` | `0` (Original) |
| zwei Ebenen tief | `https://example.org/tools/logseq/` | `2` |

So stellst du um:

1. Passe in `scripts/patch.py` die Funktion `patch_404` an. Für das Wurzelverzeichnis entfernst du ihren Aufruf in `apply()`, für ein anderes Verzeichnis trägst du den passenden Wert ein.
2. Ändere `404.html` direkt oder führe `python3 -I scripts/mirror.py .` erneut aus. Der Patch prüft auf `var segmentCount = 0;`, deshalb wirkt eine Änderung in `patch.py` nur auf ein frisch gespiegeltes `404.html`.

Ein falscher Wert betrifft nur Aufrufe unbekannter Pfade wie `…/ls-og-web/foo`. Die App selbst läuft weiter.

- **Wert zu klein:** Die Weiterleitung landet auf einer fremden Seite der Domain, zum Beispiel `uwek.github.io/`, statt in der App.
- **Wert zu groß:** Die Weiterleitung kann sich endlos wiederholen.

## Sicherheit

- Alle Projekte unter `uwek.github.io` teilen sich einen Origin, also auch IndexedDB und localStorage. Wer die Kopie produktiv nutzt, gibt ihr besser eine eigene (Sub-)Domain.
- Logseq führt `logseq/custom.js` aus dem geöffneten Graph-Ordner aus. Öffne nur Ordner, denen du vertraust.
- `scripts/mirror.py` schreibt nur innerhalb des Zielordners. Absolute Pfade, `..` und doppelt kodierte Pfade weist es ab.

## Lizenz

Logseq OG ist Open Source unter der GNU AGPL-3.0, siehe [LICENSE](LICENSE). Den Quellcode gibt es unter <https://github.com/logseq/og>. Dieses Repo ist ein Mirror des Builds, bis auf die oben genannten Änderungen unverändert, und kein offizielles Logseq-Projekt.
