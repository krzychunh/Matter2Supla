<!-- Stworzona za pomocą AI przez krzychunh k.goraczko@gmail.com 235656 -->
<!-- M2S-ID: k.goraczko@gmail.com-A7392242E795 -->

# Matter2Supla S7.17 HTTP PSRAM FIX1 — ESP32-C5 N16R8 / N32R8

**Wydanie Beta** · ESP-IDF 5.5.6 · ESP-Matter v1.5 · Matter over Thread → SUPLA

To wydanie zawiera aktualizację oprogramowania bramki Matter2Supla oraz oddzielne obrazy dla modułów ESP32-C5 z **16 MB Flash / 8 MB PSRAM (N16R8)** i **32 MB Flash / 8 MB PSRAM (N32R8)**.

## Najważniejsze zmiany

- **HTTP PSRAM FIX1:** odpowiedzi JSON panelu WWW wykorzystują globalne haki `cJSON_InitHooks`, które alokują obiekty i bufory cJSON w pamięci PSRAM (`MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT`).
- **Poprawa stabilności:** zrezygnowano z pamięciożernego `HEAP_TRACING_STANDALONE`; zachowano lekką diagnostykę wolnej pamięci i liczników nieudanych alokacji.
- **Matter / Thread / SUPLA:** aktualny kod obsługi węzłów Matter, kanałów SUPLA, odczytów, parowania i diagnostyki.
- **Panel WWW:** statusy Wi-Fi, Thread, Matter i SUPLA, widoki urządzeń, parowania, sieci i diagnostyki.
- **Wariant sprzętowy N16R8:** osobna kompilacja z nagłówkiem 16 MB Flash i 8 MB PSRAM; nie jest to plik N32R8 ze zmienioną nazwą.

## Pliki do pobrania

W sekcji **Assets** tego wydania dostępne są:

| Plik | Moduł | Adres zapisu | Typ |
| --- | --- | --- | --- |
| `Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N16R8-FULL-0x0.bin` | N16R8 | `0x0` | Czysta instalacja |
| `Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N16R8-APP-0x20000.bin` | N16R8 | `0x20000` | Aktualizacja aplikacji |
| `Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N32R8-FULL-0x0.bin` | N32R8 | `0x0` | Czysta instalacja |
| `Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N32R8-APP-0x20000.bin` | N32R8 | `0x20000` | Aktualizacja aplikacji |

Dodatkowo: manifesty JSON dla N16R8 i N32R8 oraz plik `SHA256SUMS.txt`.

## SHA256 (obrazy firmware)

```text
N16R8 FULL  e2da4884a479db9744cfe1e179d84171b2dcffeb9cc5362af08a9aa157a30e00
N16R8 APP   ba9227ae5dfd49f0df121725cdd4ce98147af2cdc4cd9a913fcdb04a9d2fc5a0
N32R8 FULL  47c85839aefb94f6cd240a4a343626144bcdc87546179b0c3417dfe4d9009444
N32R8 APP   551737905fb40b0159aaf8f16ed9d2e4af9298e3d75dccb61c5f9527c9028c61
```

Sumę pobranego pliku sprawdzisz w Windows PowerShell:

```powershell
Get-FileHash "C:\sciezka\do\firmware.bin" -Algorithm SHA256
```

## Wgrywanie — Windows PowerShell

Zapisz odpowiedni plik do folderu **Downloads**. Upewnij się, że urządzenie to **ESP32-C5**, a wariant Flash zgadza się z plikiem. Przykładowy port `COM13` należy dostosować do komputera.

**N16R8 — czysta instalacja od 0x0:**

```powershell
python -m esptool --chip esp32c5 -p COM13 -b 115200 --no-stub --before default-reset --after hard-reset write-flash --flash-mode dio --flash-freq 80m --flash-size 16MB 0x0 "$env:USERPROFILE\Downloads\Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N16R8-FULL-0x0.bin"
```

**N32R8 — czysta instalacja od 0x0:**

```powershell
python -m esptool --chip esp32c5 -p COM13 -b 115200 --no-stub --before default-reset --after hard-reset write-flash --flash-mode dio --flash-freq 80m --flash-size 32MB 0x0 "$env:USERPROFILE\Downloads\Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N32R8-FULL-0x0.bin"
```

**Aktualizacja bez kasowania ustawień:** użyj odpowiedniego pliku `APP-0x20000.bin` i zamiast `0x0` wpisz adres **`0x20000`**. Wariant Flash (`--flash-size 16MB` lub `32MB`) musi odpowiadać sprzętowi.

> **UWAGA — FULL usuwa konfigurację.** Zapis pełnego obrazu od `0x0` nadpisuje NVS: utracisz ustawienia Wi-Fi, SUPLA, dataset Thread oraz parowania Matter. Nie stosuj FULL do zwykłej aktualizacji działającej bramki. Nie wykonuj `erase-flash` dla urządzenia, którego konfigurację chcesz zachować.

## Potwierdzone testy i ograniczenia

- S7.17 N32R8: poprawna kompilacja i uruchomienie; **0 nowych błędów alokacji w teście 5 minut** przy otwartym panelu WWW.
- S7.17 N16R8: poprawna kompilacja i zweryfikowane obrazy; **test uruchomienia na fizycznej płytce nie został jeszcze potwierdzony**.
- Stabilność długoterminowa (np. 6 godzin) nie została jeszcze potwierdzona. **Status pozostaje Beta**.
- Pełny obraz nie jest aktualizacją OTA i nie zapewnia zachowania ustawień.

## Dokumentacja

- [README projektu](../README.md)
- [S7.17 HTTP PSRAM FIX1 — szczegóły zmian](RELEASE-NOTES-S7.17-HTTP-PSRAM-FIX1.md)
- [N16R8 — instalacja 16 MB Flash](FLASH-ESP32C5-N16R8-FULL-0x0.md)
- [N32R8 — instalacja 32 MB Flash](FLASH-ESP32C5-N32R8-FULL-0x0.md)

**Projekt hobbystyczny Beta**, niezależny od IKEA i SUPLA. Przed wdrożeniem sprawdź zgodność sprzętową, wersję Flash i sumy SHA256.
