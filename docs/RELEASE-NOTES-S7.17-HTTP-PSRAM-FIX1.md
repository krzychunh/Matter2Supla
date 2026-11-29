<!-- Stworzona za pomocą AI przez krzychunh k.goraczko@gmail.com 235656 -->
<!-- M2S-ID: k.goraczko@gmail.com-4FCB351BBDB1 -->

# Matter2Supla S7.17 — HTTP PSRAM FIX1 (kandydat do wydania)

**Data:** 23.11.2026  
**Sprzęt testowy:** ESP32-C5 rev 1.2; flash 32 MB, PSRAM 8 MB.  
**Status:** kompilacja i test 5-minutowy zaliczone; długotrwała stabilność w trakcie weryfikacji. **Nie oznaczać jako finalnej wersji stabilnej bez kolejnych testów.**

## Główna zmiana: alokacje HTTP/cJSON do PSRAM

- `main/m2s_web.cpp`: dodano własne funkcje `m2s_json_psram_malloc` i `m2s_json_psram_free`, instalowane poprzez `cJSON_InitHooks` w `m2s_web_init()`, zanim serwer HTTP zacznie przyjmować żądania.
- Krótkotrwałe obiekty cJSON i bufor serializacji odpowiedzi JSON są alokowane w `MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT`, aby ograniczyć obciążenie RAM wewnętrznego dostępnego dla Wi-Fi i lwIP.
- Częstotliwość odświeżania panelu **pozostaje 2500 ms**. Test izoluje zmianę alokatora, a nie zmianę natężenia żądań HTTP.
- **Uwaga techniczna:** haki cJSON są globalne; wymagają instalacji przy starcie przed pierwszym użyciem cJSON i przetestowania wszystkich endpointów korzystających z tej biblioteki. Brak PSRAM może skutkować błędem tworzenia JSON; brak automatycznego fallbacku do DMA jest zamierzony.

## Powrót do lekkiej diagnostyki RC3.3

- `main/m2s_memtrace.cpp`: cofnięto ciężką diagnostykę RC3.4 z trybem stand-alone heap tracing, zachowując lekki licznik i rejestr zdarzeń błędów alokacji.
- Konfiguracja użyta do poprawnego builda: `CONFIG_HEAP_TRACING_OFF=y`, `# CONFIG_HEAP_TRACING_STANDALONE is not set`, `# CONFIG_ESP_SYSTEM_USE_FRAME_POINTER is not set`, `CONFIG_SPIRAM_USE_MALLOC=y`.
- W projekcie źródłowym nie publikujemy lokalnego `sdkconfig`, prywatnych kluczy, danych NVS, kodów parowania Matter ani haseł.

## Wyniki testów i weryfikacji

| Scenariusz | Wynik |
| --- | --- |
| RC3.3, panel zamknięty, 5 min | 0 nowych błędów alokacji |
| RC3.3, panel otwarty, 5 min | **4 nowe błędy** |
| RC3.3, panel ponownie zamknięty, 5 min | 0 nowych błędów |
| HTTP PSRAM FIX1, panel otwarty, uptime 367–667 s | **0 nowych błędów** |
| HTTP PSRAM FIX1, uptime 195 s | Wi-Fi podłączone; Thread router; Matter gotowe; SUPLA online; 6 wpisów urządzeń zachowanych |
| Długotrwały test (6 h) | **Niepotwierdzony** — nie należy deklarować wyniku PASS |

Pomiary RC3.3 wykazały sporadyczne błędy alokacji `wifi` 192 B i `tiT` 250 B (ostatnie `tiT` co ~30 s). Test A–B–A wskazał silny związek z obciążeniem panelu HTTP, ale nie ustalił pojedynczego wywołania wewnątrz lwIP.

**Zweryfikowany lokalnie BIN aplikacji:** `esp_ot_br.bin`, 3 499 840 B (`0x356740`), SHA-256:  
`551737905fb40b0159aaf8f16ed9d2e4af9298e3d75dccb61c5f9527c9028c61`.

Kompilacja: ESP-IDF 5.5.6, ESP-Matter v1.5, `idf.py -B build-s717-rc32-alloc-context-n32r8 build`; wszystkie kroki zakończone sukcesem. Ostrzeżenia konfiguracji `SEC_CERT_DAC_PROVIDER` nie blokowały kompilacji.

## Bezpieczna aktualizacja

- Zawsze zachowaj działający plik awaryjny RC3.3.
- **Istniejąca skonfigurowana bramka:** aktualizuj *tylko aplikację* pod adresem `0x20000`. Nie wykonuj `erase-flash`, nie flashuj obrazu FULL i nie nadpisuj NVS/bootloadera/partycji, jeśli chcesz zachować Wi-Fi, dataset Thread, Matter fabric i kanały SUPLA.
- Po starcie sprawdź `/api/status`, `/api/health`, `/api/diagnostics/memory`, SUPLA i raporty Matter.
- Stan `ALPSTUGA` (Node 8) — urządzenie było odłączone od zasilania; w testach oceniać 5 aktywnych urządzeń, nie wymagać 6/6.
- Po publikacji źródeł powtórzyć kompilację czystą z `sdkconfig.defaults` i test długoterminowy; dopiero wtedy rozważyć wydanie oznaczone jako stabilne.

## Zakres gałęzi

Gałąź przygotowuje publikację **źródeł S7.17 + poprawki HTTP PSRAM FIX1** na bazie `main` (obecnie S7.16). Ten dokument może zostać dodany przed synchronizacją rzeczywistych plików projektu. **Nie scalać PR do `main`, dopóki źródła S7.17 nie zostaną przesłane i sprawdzone w CI lub lokalnej kompilacji.**
