<!-- Stworzona za pomocą AI przez krzychunh k.goraczko@gmail.com 235656 -->
<!-- M2S-ID: k.goraczko@gmail.com-56A89CCA504D -->

# RC4.7D.5 recovery guide

1. Clone this private repository.
2. Install ESP-IDF 5.5.6 and ESP-Matter using exact commits from SDK-VERSIONS.txt.
3. Initialize all required SDK submodules.
4. Apply patches/RC47D5/01-esp-matter.patch in ESP-Matter.
5. Apply patches/RC47D5/02-connectedhomeip.patch in ConnectedHomeIP.
6. Select the N16R8 or N32R8 configuration from configs/RC47D5/.
7. Restore required local configuration values removed for security.
8. Export the ESP-IDF and ESP-Matter environments.
9. Build ESP32-C5 firmware with idf.py using the selected SDKCONFIG.
10. APP offset: 0x20000. FULL image offset: 0x0.
11. Verify released binaries against SHA256SUMS.txt.

Clean-build reproducibility and runtime stability have not yet been verified.
