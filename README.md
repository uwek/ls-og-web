# ls-og-web

Sicherheitskopie der Logseq-OG-Web-App von <https://demo.logseq.com/>, gespiegelt am 3. Dezember 2026.

Die App ist ein reiner statischer Build und braucht kein Backend. Der Demo-Graph ist im JavaScript enthalten. Wer echte Daten nutzen will, öffnet über die File System Access API ein lokales Verzeichnis (Chrome oder Edge). Alles läuft im Browser.

**Live:** <https://lsog.latemus.de/>. Die alte Adresse `https://uwek.github.io/ls-og-web/` leitet dorthin weiter.

Die eigene Domain steht in der Datei `CNAME`, die DNS-Zone liegt bei INWX: `lsog` ist ein `CNAME` auf `uwek.github.io`.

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
- Gegenüber dem Original gibt es zwei Änderungen. `404.html` ist wieder im Originalzustand, siehe „Hosting in einem anderen Verzeichnis“.
  - `marketplace.html` ist entfernt. Die Seite rendert die README eines beliebigen GitHub-Repos aus `?repo=` ungefiltert per `innerHTML`. Das ist eine DOM-XSS-Lücke auf dem Origin, die auch auf demo.logseq.com besteht. Die Desktop-App ruft die Seite nur über `lsp://` auf, im Web wird sie nicht gebraucht.
  - In `js/main.js` gibt es keine Fremdladungen beim Start mehr. Das Tutorial-Video im Demo-Journal (alle 18 Sprachen) ist jetzt ein einfacher YouTube-Link statt einer Einbettung. Das Beispielbild in der Syntax-Hilfe kommt aus `img/logo.png` statt von `asset.logseq.com`.
  - KaTeX und mhchem (Formeln) sowie reveal.js (Seite → Rechtsklick auf den Titel → „Als Slides anzeigen“) lädt die App bei Bedarf aus `js/` statt von `https://asset.logseq.com/static/js/`. Dort liefert `reveal.js` 403, die Präsentationsansicht funktioniert daher auch auf demo.logseq.com nicht. In dieser Kopie funktioniert sie. Außerdem schaltet **F** dort in den Vollbildmodus, ohne dass man vorher in die Folie klicken muss. Logseq startet reveal.js mit `keyboardCondition: "focused"`, der Patch nimmt F davon aus. Pfeiltasten und andere Tasten wirken weiterhin erst nach einem Klick in die Folie, und beim Bearbeiten eines Blocks tippt F ganz normal.

  Alle Änderungen stehen in `scripts/patch.py`. `mirror.py` überspringt `marketplace.html` und wendet `patch.py` nach jedem Lauf automatisch an.
- Die App lädt nichts von außerhalb des Repos, weder beim Start noch für Formeln oder Präsentationen. Externe Inhalte kommen nur über Nutzeraktionen: Einbettungen in eigenen Notizen, Plugins und Marktplatz, Excalidraw-Bibliothek, Login und Sync sowie `:custom-css-url` / `:custom-js-url`.

## Hosting in einem anderen Verzeichnis

Die App läuft ohne Anpassung in jedem Verzeichnis. Dafür sorgen zwei Dinge, die schon im Original so sind:

- **Hash-Routing:** Seiten-Adressen stehen hinter dem `#`, zum Beispiel `https://lsog.latemus.de/#/page/xyz`. Der Server bekommt immer nur das Verzeichnis zu sehen.
- **Relative Pfade:** Alle Dateien werden als `./js/…`, `./css/…` usw. geladen.

Anpassen musst du nur die Weiterleitung in `404.html`. `segmentCount` gibt an, wie viele Pfadteile die Weiterleitung beibehält, damit sie im Verzeichnis der App bleibt:

| Hosting | Beispiel | `segmentCount` |
|---|---|---|
| eigene Domain oder User-Site im Wurzelverzeichnis (aktuell) | `https://lsog.latemus.de/` | `0` (Original) |
| GitHub Project Pages ohne eigene Domain | `https://uwek.github.io/ls-og-web/` | `1` |
| zwei Ebenen tief | `https://example.org/tools/logseq/` | `2` |

So stellst du um:

1. Trage den Wert oben in `scripts/patch.py` bei `SEGMENT_COUNT` ein.
2. Führe `python3 -I scripts/patch.py .` aus. Der Patch wirkt auf das Original und auf ein schon gepatchtes `404.html`. `mirror.py` wendet ihn außerdem nach jedem Lauf an.

Ein falscher Wert betrifft nur Aufrufe unbekannter Pfade wie `https://lsog.latemus.de/foo`. Die App selbst läuft weiter.

- **Wert zu klein:** Die Weiterleitung landet auf einer fremden Seite der Domain, zum Beispiel `uwek.github.io/` bei Project Pages, statt in der App.
- **Wert zu groß:** Die Weiterleitung kann sich endlos wiederholen.

## Sicherheit

- Die App läuft unter der eigenen Subdomain `lsog.latemus.de`. Ihr Origin, also IndexedDB und localStorage, ist damit von den anderen Pages-Projekten unter `uwek.github.io` getrennt.
- Verifiziere `latemus.de` bei GitHub unter Profil → Settings → Pages → Verified domains. Sonst könnte ein fremdes Pages-Repo eine Subdomain beanspruchen, deren CNAME auf `uwek.github.io` zeigt (Subdomain-Takeover).
- Logseq führt `logseq/custom.js` aus dem geöffneten Graph-Ordner aus. Öffne nur Ordner, denen du vertraust.
- `scripts/mirror.py` schreibt nur innerhalb des Zielordners. Absolute Pfade, `..` und doppelt kodierte Pfade weist es ab.

## Lizenz

Logseq OG ist Open Source unter der GNU AGPL-3.0, siehe [LICENSE](LICENSE). Den Quellcode gibt es unter <https://github.com/logseq/og>. Dieses Repo ist ein Mirror des Builds, bis auf die oben genannten Änderungen unverändert, und kein offizielles Logseq-Projekt.
