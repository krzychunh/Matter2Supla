# Zrzuty ekranu panelu WWW Matter2Supla S7.17

W tym katalogu publikujemy **rzeczywiste zrzuty ekranu** z działającego firmware S7.17 HTTP PSRAM FIX1. Historyczny podgląd `docs/PODGLAD-PANEL-S716.html` nie jest zrzutem aktualnego urządzenia.

## Proponowana galeria

| Plik | Ekran | Zalecany kadr |
| --- | --- | --- |
| `dashboard-s717.png` | Pulpit | Pasek statusów Wi-Fi / Thread / Matter / SUPLA, podstawowe informacje systemowe |
| `devices-s717.png` | Czujniki | Karty urządzeń Matter, temperatura / wilgotność / bateria, stan subskrypcji |
| `supla-s717.png` | SUPLA | Status połączenia, mapowanie kanałów do czujników |
| `diagnostics-s717.png` (opcjonalnie) | System | Informacje o pamięci i liczniku błędów alokacji |

## Jak wykonać bezpieczne zrzuty

1. Na komputerze w tej samej sieci otwórz panel bramki przez jej aktualny adres IP.
2. Ustaw okno na szerokość ok. 1400–1600 pikseli. Wykonaj osobne zrzuty poszczególnych zakładek.
3. **Przed publikacją ukryj:** domowe SSID, prywatne adresy IP (jeśli nie chcesz ich ujawniać), e-mail SUPLA, tokeny, hasła, kody `MT:` / PIN Matter, identyfikatory umożliwiające parowanie, dokładne adresy urządzeń i inne dane prywatne.
4. Nie modyfikuj wskaźników działania i pomiarów w sposób, który sugerowałby nieistniejące funkcje. Jeśli stosujesz dane przykładowe, podpisz obraz „widok demonstracyjny”.
5. Wgraj obrazy do tego katalogu, a następnie dodaj linki do README:

```markdown
### Zrzuty ekranu S7.17

![Pulpit Matter2Supla S7.17](docs/screenshots/dashboard-s717.png)

![Czujniki Matter](docs/screenshots/devices-s717.png)

![Integracja SUPLA](docs/screenshots/supla-s717.png)
```

**Uwaga:** nie dodawaj powyższych linków do głównego README, dopóki odpowiednie pliki PNG faktycznie nie istnieją w repozytorium.

## Weryfikacja

Po dodaniu zrzutów otwórz README na GitHubie i sprawdź, czy obrazy poprawnie się wyświetlają na komputerze i telefonie. Obrazy powinny pochodzić z tej samej wersji firmware, którą opisuje README.
