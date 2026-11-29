#!/usr/bin/env python3
# Stworzona za pomocą AI przez krzychunh k.goraczko@gmail.com 235656
# M2S-ID: k.goraczko@gmail.com-C3BFD18E6F64

"""Build/publish a verified ESP32-C5 N32R8 FULL @0x0 image from local compiled FIX1 artifacts.

Offline merge: no ESP-IDF dependencies. The merged image only includes the
bootloader at 0x2000, partition table at 0x8000, and tested app at 0x20000;
all unoccupied bytes are 0xff. This is a CLEAN INSTALL image: NVS is blanked.
"""
import argparse
import datetime as dt
import hashlib
import json
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path('/home/m2s/matter2supla/work/v093-matter-stage9c-X0WpF1cN/supla-stage11e-auto-discovery/project')
BUILD = 'build-s717-rc32-alloc-context-n32r8'
REPO = 'https://github.com/krzychunh/Matter2Supla.git'
GITHUB_NAME = 'krzychunh'
GITHUB_EMAIL = '143592416+krzychunh@users.noreply.github.com'
APP_SHA256 = '551737905fb40b0159aaf8f16ed9d2e4af9298e3d75dccb61c5f9527c9028c61'
IMAGE = 'Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N32R8-FULL-0x0.bin'
MANIFEST = 'Matter2Supla-S7.17-HTTP-PSRAM-FIX1-N32R8-MANIFEST.json'
OUT = Path('/mnt/c/Users/Sztorm/Downloads')
BOOT_SHA256 = 'cf3e0129e0c582159dce7a4080169318e6715847b62d2acc3440e8f6f3d4bdfb'
PARTITION_SHA256 = 'f8b1edd523218e4909980d9db45cbee507653ca4773f039b3c2275bd1fe18850'
FULL_SHA256 = '47c85839aefb94f6cd240a4a343626144bcdc87546179b0c3417dfe4d9009444'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(*cmd, cwd=None):
    print('+ ' + ' '.join(str(x) for x in cmd), flush=True)
    subprocess.run([str(x) for x in cmd], cwd=cwd, check=True)


def error(msg):
    raise RuntimeError(msg)


def validate_config(project):
    conf = project / 'sdkconfig'
    if not conf.is_file():
        error(f'Brak sdkconfig: {conf}')
    text = conf.read_text(encoding='utf-8', errors='replace')
    required = ['CONFIG_ESPTOOLPY_FLASHSIZE_32MB=y',
                'CONFIG_SPIRAM_USE_MALLOC=y',
                'CONFIG_HEAP_TRACING_OFF=y']
    for setting in required:
        if setting not in text.splitlines():
            error(f'Konfiguracja nie potwierdza FIX1/N32R8: {setting}')
    if 'CONFIG_HEAP_TRACING_STANDALONE=y' in text:
        error('Wykryto niebezpieczny HEAP_TRACING_STANDALONE (RC3.4)')
    if 'CONFIG_PARTITION_TABLE_CUSTOM_FILENAME="partitions_32mb.csv"' not in text:
        error('sdkconfig nie wskazuje oczekiwanej tablicy partycji N32R8')
    return conf


def make_image(project, out):
    validate_config(project)
    bld = project / BUILD
    entries = [
        (0x2000, bld / 'bootloader/bootloader.bin', 'bootloader'),
        (0x8000, bld / 'partition_table/partition-table.bin', 'partition_table'),
        (0x20000, bld / 'esp_ot_br.bin', 'app'),
    ]
    loaded = []
    for offset, file, label in entries:
        if not file.is_file():
            error(f'Brak {label}: {file}; najpierw wykonaj kompilacje FIX1 w WSL')
        data = file.read_bytes()
        if not data:
            error(f'Pusty plik: {file}')
        loaded.append((offset, data, label))
        print(f'{label:<16} offset=0x{offset:x} bytes={len(data)} sha256={digest(data)}')
    if digest(loaded[0][1]) != BOOT_SHA256:
        error('Bootloader SHA256 jest inny niz w BUILD OK z 2026-11-23; publikacja wstrzymana')
    if digest(loaded[1][1]) != PARTITION_SHA256:
        error('Tablica partycji SHA256 jest inna niz w BUILD OK z 2026-11-23; publikacja wstrzymana')
    if digest(loaded[-1][1]) != APP_SHA256:
        error('Aplikacja ma INNA sume SHA256 niz przetestowany FIX1. STOP; nie publikujemy niezweryfikowanego obrazu.')
    if loaded[0][1][0] != 0xe9 or loaded[2][1][0] != 0xe9:
        error('Blad magic bootloader/app: oczekiwano 0xE9')
    if loaded[1][1][:2] != b'\xaa\x50':
        error('Blad magic partition-table: oczekiwano AA 50')
    if len(loaded[0][1]) > 0x6000:
        error('Bootloader przekracza obszar przed tablica partycji')
    if len(loaded[1][1]) > 0x1000:
        error('Tablica partycji przekracza obszar 0x8000..0x9000')
    # ESP-IDF partition entry: magic 0x50AA, type, subtype, offset, size, label, flags.
    part_entries=[]
    pt=loaded[1][1]
    for at in range(0, len(pt)-31, 32):
        if pt[at:at+2] == b'\xeb\xeb':  # MD5 marker
            break
        if pt[at:at+2] == b'\xff\xff':
            break
        if pt[at:at+2] != b'\xaa\x50':
            error(f'Nierozpoznany wpis partition table przy 0x{at:x}')
        part_type,subtype,offset,size = struct.unpack_from('<BBII',pt,at+2)
        label=pt[at+12:at+28].split(b'\0',1)[0].decode('ascii',errors='replace')
        part_entries.append((label,part_type,subtype,offset,size))
    print('PARTITIONS:',part_entries)
    if not any(t == 0 and sub == 0 and off == 0x20000 and size == 0x800000 and label == 'factory' for label,t,sub,off,size in part_entries):
        error('Tablica partycji nie zawiera oczekiwanej factory 0x20000 / 8 MB; STOP')
    if not any(label == 'nvs' and t == 1 and off == 0x9000 for label,t,sub,off,size in part_entries):
        error('Tablica partycji nie zawiera nvs przy 0x9000; STOP')
    if any(off+size>32*1024*1024 for label,t,sub,off,size in part_entries):
        error('Partycja przekracza rozmiar flash 32 MB')
    if len(loaded[2][1]) > 0x800000:
        error('Aplikacja nie miesci sie w partycji factory 8 MB')
    if loaded[2][0]+len(loaded[2][1]) > 32*1024*1024:
        error('Obraz przekracza 32 MB flash')
    full = bytearray()
    for offset, data, label in loaded:
        if len(full) > offset:
            error(f'Nakladanie partycji: {label}')
        full.extend(b'\xff' * (offset - len(full)))
        full.extend(data)
    if full[0x9000:0x20000] != bytes([0xff]) * (0x20000-0x9000):
        error('Niespodziewana zawartosc w obszarze NVS/PHY')
    out.mkdir(parents=True, exist_ok=True)
    full_path = out / IMAGE
    full_path.write_bytes(full)
    actual = full_path.read_bytes()
    if len(actual) != len(full) or any(actual[off:off+len(b)] != b for off,b,_ in loaded):
        error('Bledna weryfikacja zapisanego FULL BIN')
    sha = digest(actual)
    if sha != FULL_SHA256:
        error(f'Pelny obraz ma nieoczekiwany SHA256: {sha}; oczekiwano {FULL_SHA256}')
    manifest = {
        'project':'Matter2Supla', 'version':'S7.17 HTTP PSRAM FIX1 Beta',
        'target':'ESP32-C5 N32R8, 32MB flash, 8MB PSRAM',
        'format':'raw merged image', 'flash_offset':'0x0',
        'flash_size':'32MB', 'flash_mode':'dio', 'flash_freq':'80m',
        'full_filename':IMAGE, 'full_size_bytes':len(actual), 'full_sha256':sha,
        'images':[{'name':label, 'offset':f'0x{off:x}', 'size_bytes':len(blob),
                   'sha256':digest(blob)} for off,blob,label in loaded],
        'blank_bytes':'0xFF', 'nvs_blank_on_full_flash':True,
        'app_sha256_is_verified_FIX1':True,
        'published_test':'5 min open web panel: 0 allocation failures',
        'long_term_stability':'not yet confirmed',
        'created_utc':dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    }
    (out / MANIFEST).write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n', encoding='utf-8')
    print(f'\nBUILD OK: {full_path}\nSHA256: {sha}\nSIZE: {len(actual)} B')
    print('UWAGA: FULL @0x0 nadpisuje NVS; parowania Matter, Thread i SUPLA zostana utracone!')
    return full_path, out / MANIFEST


def publish(full, manifest):
    with tempfile.TemporaryDirectory(prefix='m2s-release-n32r8-') as td:
        repo = Path(td) / 'repo'
        run('git', 'clone', '--depth', '1', '--branch', 'main', REPO, repo)
        fw = repo / 'firmware'
        fw.mkdir(exist_ok=True)
        shutil.copyfile(full, fw / IMAGE)
        shutil.copyfile(manifest, fw / MANIFEST)
        scripts = repo / 'scripts'
        scripts.mkdir(exist_ok=True)
        shutil.copyfile(Path(__file__).resolve(), scripts / 'M2S-BUILD-PUBLISH-FULL-N32R8.py')
        run('git','-C',repo,'config','user.name',GITHUB_NAME)
        run('git','-C',repo,'config','user.email',GITHUB_EMAIL)
        # Repo ignores *.bin globally. Force-add only the intentionally published release image.
        run('git','-C',repo,'add','-f','--',f'firmware/{IMAGE}')
        run('git','-C',repo,'add','--',f'firmware/{MANIFEST}', 'scripts/M2S-BUILD-PUBLISH-FULL-N32R8.py')
        run('git','-C',repo,'diff','--cached','--check')
        pending = subprocess.run(['git','-C',str(repo),'diff','--cached','--quiet'])
        if pending.returncode == 0:
            print('Pliki sa juz na GitHubie; nic nie zmieniono')
            return
        run('git','-C',repo,'commit','-m','release: publish verified S7.17 N32R8 FULL 0x0 firmware')
        run('git','-C',repo,'push','origin','HEAD:refs/heads/main')
    print('PUSH OK: https://github.com/krzychunh/Matter2Supla/tree/main/firmware')
    print('BIN: https://github.com/krzychunh/Matter2Supla/blob/main/firmware/' + IMAGE)


def main():
    p=argparse.ArgumentParser(description='Zbuduj/publikuj Matter2Supla FIX1 FULL image od 0x0 dla ESP32-C5 N32R8.')
    p.add_argument('--project',type=Path,default=PROJECT)
    p.add_argument('--out',type=Path,default=OUT)
    p.add_argument('--publish',action='store_true',help='Jawna zgoda na publikacje obrazu na publicznym GitHubie')
    a=p.parse_args()
    full,manifest = make_image(a.project,a.out)
    if a.publish:
        publish(full,manifest)
    else:
        print('TRYB PRZYGOTOWANIA: GitHub nie zostal zmieniony. Uzyj --publish, aby opublikowac publicznie.')

if __name__=='__main__':
    try:
        main()
    except (RuntimeError, FileNotFoundError, subprocess.CalledProcessError, PermissionError) as e:
        print(f'ERROR: {e}',file=sys.stderr)
        sys.exit(1)
