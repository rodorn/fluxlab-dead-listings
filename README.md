# FluxLab Dead Listings

Audyt martwych ofert (404 -> 301 recovery) dla komisów i dealerów samochodowych.

Gdy komis sprzeda auto, karta oferty najczęściej zaczyna zwracać twardy błąd **404**
zamiast przekierowania **301**. Efekt: setki martwych adresów miesięcznie, spalony budżet
crawlowania Google, spadek pozycji w wynikach wyszukiwania i leady lądujące na pustej
stronie (z linków wewnętrznych i social mediów). To wymierna, ciągła strata ruchu.

Narzędzie skanuje domenę komisu, wykrywa problem i generuje gotowy do wdrożenia pakiet naprawczy.

## Co robi

1. **Zbiera** adresy z `sitemap.xml` (obsługa indeksów i pod-map) oraz z linków wewnętrznych (crawl).
2. **Wykrywa**:
   - karty ofert zwracające 404/410 (twardy błąd zamiast przekierowania),
   - linki "w pustkę" (odnośniki z żywych podstron do martwych kart),
   - poprawne przekierowania 301/308 (żeby nie ruszać tego, co działa),
   - problemy w sitemap: martwe wpisy, duplikaty, brakujące żywe oferty.
3. **Generuje**:
   - **1-stronicowy PDF-dowód** ("X martwych kart, Y linków w pustkę, brak przekierowań"),
   - **mapę przekierowań 301** jako CSV + gotowe reguły `nginx` i `.htaccess`,
   - **poprawioną sitemap** zawierającą wyłącznie żywe adresy.

## Wymagania

- Python 3.10+
- `requests`, `beautifulsoup4` (instalowane automatycznie)
- `google-chrome-stable` (do renderu PDF; bez niego zapisywany jest fallback HTML)

## Instalacja

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Uruchomienie

### Tryb PRZYKLAD (offline, bez sieci)

Działa na wbudowanym, fikcyjnym zestawie `tests/sample/` (oznaczony PRZYKLAD). Nie wykonuje
żadnych zapytań sieciowych, służy do demonstracji i testów.

```bash
fluxlab-dead-listings sample --out out --prefix sample
```

### Tryb LIVE (realna domena komisu)

```bash
fluxlab-dead-listings live https://komis-przyklad.pl --out out
# opcjonalnie:
#   --sitemap https://komis-przyklad.pl/sitemap_index.xml
#   --max-pages 500
#   --delay 1.5          # throttling: opóźnienie między zapytaniami (s)
#   -v                   # log statusów HTTP
```

Crawler respektuje throttling (domyślnie 1 zapytanie/s), używa własnego User-Agenta i
odwiedza wyłącznie publiczne podstrony tej samej domeny.

## Wynik

W katalogu `--out` powstają:

| Plik                      | Zawartość                                             |
| ------------------------- | ----------------------------------------------------- |
| `<prefix>_raport.pdf`     | 1-stronicowy PDF-dowód dla klienta                    |
| `<prefix>_301.csv`        | mapa przekierowań (source, target, kod, uzasadnienie) |
| `<prefix>_301.nginx.conf` | gotowe reguły do bloku `server {}` nginx              |
| `<prefix>_301.htaccess`   | gotowe reguły `Redirect 301` dla Apache               |
| `<prefix>_sitemap.xml`    | poprawiona sitemap (same żywe adresy)                 |

Przykładowe pliki wynikowe są w `out/` (`sample_*`).

## Testy

```bash
pytest -q
```

Testy pokrywają: wykrywanie 404 vs 301, generowanie mapy 301, parsowanie sitemap
(indeksy, duplikaty, uszkodzony XML) oraz pełny przebieg audytu na zestawie PRZYKLAD.

## Cennik

- **Audyt + mapa 301 (one-off):** 600-1500 zł
- **Monitor martwych ofert** (automatyczny crawl co tydzień, alert + świeża mapa 301): 150-300 zł/mc

## Bezpieczeństwo

Narzędzie nie zawiera żadnych sekretów ani kluczy. Skanuje wyłącznie publicznie dostępne
strony. Do audytu cudzej domeny nie są wymagane żadne dane logowania.

---

FluxLab, automatyzacja procesów i SEO dla firm. [fluxlab.pl](https://fluxlab.pl) (usługa: https://fluxlab.pl/alert-nowych-ogloszen-auta)
