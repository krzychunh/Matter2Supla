<!-- Stworzona za pomocą AI przez krzychunh k.goraczko@gmail.com 235656 -->
<!-- M2S-ID: k.goraczko@gmail.com-F7BFD18AF0DB -->

# Matter2Supla S7.17 HTTP PSRAM FIX1 — FULL-0x0 dla ESP32-C5 N32R8

**Wersja:** S7.17 HTTP PSRAM FIX1 Beta (23.11.2026).  
**Sprzęt:** wyłącznie ESP32-C5, **32 MB Flash / 8 MB PSRAM** (`N32R8`).  
**Zastosowanie:** **czysta instalacja** albo świadome zastąpienie wszystkich danych konfiguracji.

> **OSTRZEŻENIE — utrata ustawień.** `FULL-0x0.bin` zapisany od `0x0` zajmuje również obszar NVS. Usuwa wcześniejsze hasła Wi-Fi, konfigurację SUPLA, dataset Thread i dane sparowania Matter. **Nie używaj do zwykłej aktualizacji działającej bramki.** W takim przypadku aktualizuj tylko aplikację (`esp_ot_br.bin`) pod `0x20000` i zachowaj kopię zapasową.

## Struktura obrazu

| Element | Adres we Flash | Uwagi |
| --- | --- | --- |
| Puste miejsce przed bootloaderem | `0x000000` | `0xFF` |
| Bootloader ESP32-C5 | `0x002000` | `bootloader.bin` |
| Tablica partycji | `0x008000` | `partition-table.bin` |
| NVS i `phy_init` | od `0x009000` | `0xFF` w obrazie FULL — ustawienia zostaną wyczyszczone |
| Aplikacja S7.17 HTTP PSRAM FIX1 | `0x020000` | `esp_ot_br.bin` |

Obraz **nie musi mieć 32 MB rozmiaru**. `N32` oznacza pojemność fizycznej pamięci Flash. Plik scalony kończy się za aplikacją i zawiera odpowiednie odstępy wypełnione `0xFF`.

Aplikacja FIX1, która przeszła test, ma rozmiar `0x356740` = 3 499 840 B oraz **SHA256 `551737905fb40b0159aaf8f16ed9d2e4af9298e3d75dccb61c5f9527c9028c61`**. Program przygotowujący FULL sprawdza dokładnie tę sumę przed utworzeniem i wysłaniem obrazu na GitHub.

## Pobranie obrazu

Po opublikowaniu skompilowanego obrazu na GitHubie znajdziesz go w katalogu [`firmware/`](../firmware/):

`Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N32R8-FULL-0x0.bin`

W tym samym katalogu znajduje się manifest JSON z SHA256 pełnego obrazu, rozmiarem oraz sumami SHA256 składników. **Nie należy pobierać ani flashować obrazu, dopóki rzeczywisty plik BIN i manifest nie są opublikowane.** Sama ta instrukcja nie jest obrazem firmware.

## Budowanie i publikacja z wcześniej przetestowanego projektu WSL

Oczekiwane źródła (zaktualizowane do FIX1):

`/home/m2s/matter2supla/work/v093-matter-stage9c-X0WpF1cN/supla-stage11e-auto-discovery/project`

Oczekiwany katalog z kompilacją:

`build-s717-rc32-alloc-context-n32r8`

Narzędzie `M2S-BUILD-PUBLISH-FULL-N32R8.py` sprawdza `sdkconfig` (32MB Flash, PSRAM, wyłączony standalone heap trace), obecność bootloadera, poprawną tablicę partycji, format plików BIN i SHA256 **przetestowanej** aplikacji. Następnie scala obrazy dokładnie pod adresami `0x2000`, `0x8000` i `0x20000`, uzupełnia puste obszary bajtami `0xFF` oraz generuje manifest.

Najpierw lokalne przygotowanie (bez GitHub):

```bash
python3 /mnt/c/Users/Sztorm/Downloads/M2S-BUILD-PUBLISH-FULL-N32R8.py
```

Po sprawdzeniu wyniku wyraźna publikacja na GitHubie:

```bash
python3 /mnt/c/Users/Sztorm/Downloads/M2S-BUILD-PUBLISH-FULL-N32R8.py --publish
```

Druga komenda tworzy commit i wysyła obraz do `main` przez uwierzytelnienie Git używane w WSL. Nie trzeba ponownie flashować ani restartować urządzenia w celu przygotowania obrazu.

## Wgrywanie FULL-0x0 w Windows PowerShell

Podłącz docelowy ESP32-C5 N32R8 kablem USB, zamknij programy używające portu COM i pobierz **rzeczywisty** plik `FULL-0x0.bin` z repozytorium.

W terminalu Windows PowerShell (przykład `COM13`):

```powershell
$bin="$env:USERPROFILE\Downloads\Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N32R8-FULL-0x0.bin"; if (!(Test-Path $bin)) { throw "Brak obrazu FULL" }; python -m esptool --chip esp32c5 -p COM13 -b 115200 --no-stub --before default-reset --after hard-reset write-flash --flash-mode dio --flash-freq 80m --flash-size 32MB 0x0 $bin
```

Przed flashowaniem porównaj `(Get-FileHash $bin -Algorithm SHA256).Hash` z polem `full_sha256` z opublikowanego manifestu. Nie używaj w tym poleceniu obrazu `APP` przeznaczonego pod `0x20000`.

**Po uruchomieniu:** skonfiguruj ponownie Wi-Fi, Matter/Thread i SUPLA, następnie sprawdź `/api/status`, `/api/health`, czujniki i kanały. Wdrożenie nie przywraca dawnych sparowań. Jeśli potrzebujesz zachować parowania, skorzystaj zamiast tego z aktualizacji APP-only.

## Stan testów S7.17

- Udana kompilacja ESP-IDF 5.5.6 / ESP-Matter v1.5.
- Pomyślny test FIX1: **0** nowych błędów alokacji w **5 minut** przy otwartym panelu WWW; Wi-Fi, Thread, Matter i SUPLA uruchomione.
- **Długi test stabilności oraz instalacja od `0x0` na świeżym urządzeniu nie zostały jeszcze potwierdzone.** Wydanie ma status **Beta**, nie produkcyjny.

Wersje N16R8 i N32R8 nie są zamienne. W razie niepewności sprawdź parametry fizycznego układu Flash/PSRAM przed wgrywaniem.
