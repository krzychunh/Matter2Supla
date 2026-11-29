<!-- Stworzona za pomocą AI przez krzychunh k.goraczko@gmail.com 235656 -->
<!-- M2S-ID: k.goraczko@gmail.com-16E06F0B4546 -->

# Matter2Supla S7.17 HTTP PSRAM FIX1 — ESP32-C5 N16R8

**Cel:** ESP32-C5, **16 MB Flash / 8 MB PSRAM**, kompilacja pełnego obrazu `FULL-0x0.bin` i aplikacji `APP-0x20000.bin`.

> **Status:** procedura kompilacji została przygotowana; gotowego obrazu N16R8 nie ma jeszcze w repozytorium. N16R8 wymaga oddzielnej kompilacji ESP-IDF 5.5.6 z poprawnie ustawionym 16 MB Flash. **Nie używaj pliku N32R8 na module N16R8.**

## Używany układ pamięci

| Element | Offset | Rozmiar |
| --- | --- | --- |
| Bootloader | `0x2000` | wg kompilacji |
| Partition table | `0x8000` | 3 KB |
| NVS | `0x9000` | `0x10000` (64 KB) |
| `phy_init` | `0x19000` | `0x1000` (4 KB) |
| `factory` (aplikacja) | `0x20000` | `0x800000` (8 MB) |

Układ mieści się w 16 MB flash. Pozostała przestrzeń nie jest zajmowana przez tę tablicę partycji; nie ma slotów OTA.

## Przygotowanie i kompilacja w WSL

W katalogu `C:\Users\Sztorm\Downloads` zapisz skrypt `M2S-BUILD-PUBLISH-FULL-N16R8.py` przygotowany dla tej wersji. Skrypt korzysta z istniejących źródeł S7.17 HTTP PSRAM FIX1 w:

`/home/m2s/matter2supla/work/v093-matter-stage9c-X0WpF1cN/supla-stage11e-auto-discovery/project`.

Uruchom w Ubuntu WSL:

```bash
python3 /mnt/c/Users/Sztorm/Downloads/M2S-BUILD-PUBLISH-FULL-N16R8.py
```

Skrypt:

1. Sprawdza poprawkę cJSON/PSRAM i wyłączenie `HEAP_TRACING_STANDALONE`.
2. Tworzy osobny `sdkconfig.n16r8` z `CONFIG_ESPTOOLPY_FLASHSIZE_16MB=y` i `partitions_16mb.csv` (nie modyfikuje `sdkconfig` N32R8).
3. Buduje projekt w osobnym `build-s717-http-psram-fix1-n16r8`.
4. Weryfikuje nagłówek bootloadera (DIO, 16 MB, 80 MHz), zakresy partycji i rozmiar aplikacji.
5. Scala bootloader, tablicę partycji i aplikację w jeden obraz od `0x0`, wypełnia luki bajtami `0xFF`, tworzy manifest SHA256.

Po `BUILD OK` w `C:\Users\Sztorm\Downloads` powinny pojawić się:

- `Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N16R8-FULL-0x0.bin`
- `Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N16R8-APP-0x20000.bin`
- `Matter2Supla-S7.17-HTTP-PSRAM-FIX1-N16R8-MANIFEST.json`

Sumy kontrolne powstaną **dopiero po faktycznej kompilacji** i muszą być zgodne z manifestem.

## Publikacja plików na GitHubie

Po sprawdzeniu BUILD OK i sum kontrolnych, w WSL:

```bash
python3 /mnt/c/Users/Sztorm/Downloads/M2S-BUILD-PUBLISH-FULL-N16R8.py --publish
```

Publikuje oba pliki BIN, manifest i skrypt pod `firmware/` oraz `scripts/` na gałęzi `main`. Jest to **jawna osobna operacja**, nie wykonuje flashowania ESP32.

## Instalacja na ESP32-C5 N16R8 — Windows PowerShell

**Przed rozpoczęciem zweryfikuj, że układ ma rzeczywiście 16 MB Flash oraz 8 MB PSRAM**, a plik BIN jest wynikiem N16R8, nie N32R8.

**Czysta instalacja — kasuje dotychczasowe ustawienia:**

```powershell
$bin="$env:USERPROFILE\Downloads\Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N16R8-FULL-0x0.bin"; if (!(Test-Path $bin)) { throw "Brak pliku FULL N16R8" }; python -m esptool --chip esp32c5 -p COM13 -b 115200 --no-stub --before default-reset --after hard-reset write-flash --flash-mode dio --flash-freq 80m --flash-size 16MB 0x0 $bin
```

**Aktualizacja istniejącego urządzenia bez utraty danych — tylko aplikacja:**

```powershell
$bin="$env:USERPROFILE\Downloads\Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N16R8-APP-0x20000.bin"; if (!(Test-Path $bin)) { throw "Brak pliku APP N16R8" }; python -m esptool --chip esp32c5 -p COM13 -b 115200 --no-stub --before default-reset --after hard-reset write-flash --flash-mode dio --flash-freq 80m --flash-size 16MB 0x20000 $bin
```

W obu przypadkach **przed flashowaniem sprawdź SHA256** z manifestem poleceniem `Get-FileHash <ścieżka> -Algorithm SHA256`.

> **Ostrzeżenie:** FULL zapisany od `0x0` zastąpi obszar NVS bajtami `0xFF`, usunie ustawienia Wi-Fi i SUPLA, dataset Thread oraz sparowania Matter. Nie używaj `erase-flash`, jeśli zależy Ci na tych danych. Sam wariant N16R8 nie został jeszcze przetestowany na fizycznym module; opublikowana wersja ma status Beta.

## Śledzenie zgodności

Źródłem zmian S7.17 jest [opis HTTP PSRAM FIX1](RELEASE-NOTES-S7.17-HTTP-PSRAM-FIX1.md). Odczytany na bramce pięciominutowy wynik **0 błędów alokacji** dotyczył wariantu **N32R8**, a nie N16R8. Wariant N16R8 wymaga własnego testu startu i stabilności po zbudowaniu.
