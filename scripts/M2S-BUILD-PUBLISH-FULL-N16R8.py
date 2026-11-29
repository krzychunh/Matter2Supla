#!/usr/bin/env python3
# Stworzona za pomocą AI przez krzychunh k.goraczko@gmail.com 235656
# M2S-ID: k.goraczko@gmail.com-5B4AAD52EA6D

"""Build ESP32-C5 N16R8 S7.17 HTTP PSRAM FIX1 firmware from WSL sources.

This does NOT reuse/rename N32R8 binaries: it builds using an independent
SDKCONFIG path and build directory, then checks 16MB Flash bootloader headers
and partition ranges. Publishing is an explicit, separate --publish action.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path('/home/m2s/matter2supla/work/v093-matter-stage9c-X0WpF1cN/supla-stage11e-auto-discovery/project')
IDF = Path('/home/m2s/matter2supla/sdk/esp-idf-v5.5.6')
MATTER = Path('/home/m2s/matter2supla/sdk/esp-matter-v15')
BUILD_NAME = 'build-s717-http-psram-fix1-n16r8'
CONFIG_NAME = 'sdkconfig.n16r8'
PART_NAME = 'partitions_16mb.csv'
FULL_NAME = 'Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N16R8-FULL-0x0.bin'
APP_NAME = 'Matter2Supla-S7.17-HTTP-PSRAM-FIX1-ESP32C5-N16R8-APP-0x20000.bin'
MANIFEST_NAME = 'Matter2Supla-S7.17-HTTP-PSRAM-FIX1-N16R8-MANIFEST.json'
REPO = 'https://github.com/krzychunh/Matter2Supla.git'
OUT = Path('/mnt/c/Users/Sztorm/Downloads')
FLASH_BYTES = 16 * 1024 * 1024
EXPECTED_FACTORY_OFFSET = 0x20000
EXPECTED_FACTORY_SIZE = 0x800000
BOOT_OFFSET, TABLE_OFFSET, APP_OFFSET = 0x2000, 0x8000, 0x20000


def fail(message):
    raise RuntimeError(message)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def cmd(args, **kwargs):
    print('+ ' + ' '.join(str(x) for x in args), flush=True)
    subprocess.run([str(x) for x in args], check=True, **kwargs)


def read_source(project):
    conf = project / 'sdkconfig'
    if not conf.is_file():
        fail(f'Brak sdkconfig bazowego: {conf}')
    text = conf.read_text(encoding='utf-8')
    if 'CONFIG_IDF_TARGET="esp32c5"' not in text:
        fail('Bazowy sdkconfig nie jest dla ESP32-C5')
    for required in ('CONFIG_SPIRAM_USE_MALLOC=y', 'CONFIG_HEAP_TRACING_OFF=y',
                     'CONFIG_ESPTOOLPY_FLASHSIZE_32MB=y'):
        if required not in text.splitlines():
            fail(f'Bazowy sdkconfig nie zawiera {required}. Nie zmieniam konfiguracji!')
    if 'CONFIG_HEAP_TRACING_STANDALONE=y' in text:
        fail('Wykryto RC3.4 HEAP_TRACING_STANDALONE; wstrzymano build')
    web = project / 'main/m2s_web.cpp'
    src = web.read_text(encoding='utf-8', errors='replace')
    if 'cJSON_InitHooks(&m2s_json_hooks)' not in src or 'MALLOC_CAP_SPIRAM' not in src:
        fail('Nie wykryto HTTP PSRAM FIX1 w main/m2s_web.cpp')
    # Do not touch original sdkconfig; the N16R8 project gets its own copy.
    return text


def config_rewrite(text):
    lines = []
    for line in text.splitlines():
        if re.fullmatch(r'(?:# )?CONFIG_ESPTOOLPY_FLASHSIZE_(?:1|2|4|8|16|32|64|128)MB(?:=y| is not set)', line):
            continue
        if line.startswith('CONFIG_ESPTOOLPY_FLASHSIZE="'):
            continue
        if line.startswith('CONFIG_PARTITION_TABLE_CUSTOM_FILENAME='):
            continue
        if line.startswith('CONFIG_PARTITION_TABLE_FILENAME='):
            continue
        lines.append(line)
    lines.extend([
        'CONFIG_ESPTOOLPY_FLASHSIZE_16MB=y',
        'CONFIG_ESPTOOLPY_FLASHSIZE="16MB"',
        f'CONFIG_PARTITION_TABLE_CUSTOM_FILENAME="{PART_NAME}"',
        f'CONFIG_PARTITION_TABLE_FILENAME="{PART_NAME}"',
    ])
    result = '\n'.join(lines) + '\n'
    if 'CONFIG_ESPTOOLPY_FLASHSIZE_32MB=y' in result:
        fail('Bledna konwersja sdkconfig: pozostala opcja 32 MB')
    return result


def make_partition_csv(project):
    original = project / 'partitions_32mb.csv'
    if not original.is_file():
        fail(f'Brak {original}')
    text = original.read_text(encoding='utf-8')
    # Deliberately preserve the proven N32 partition positions: 0x20000 + 8MB < 16MB.
    if '0x800000' not in text or '0x10000' not in text:
        fail('Nieoczekiwana zmiana formatu/rozmiarow partycji 32 MB')
    text = text.replace('32 MiB', '16 MiB').replace('32MB', '16MB')
    file = project / PART_NAME
    if file.exists() and file.read_text(encoding='utf-8') != text:
        fail(f'{file} istnieje z innymi danymi. Nie nadpisuje bez sprawdzenia.')
    file.write_text(text, encoding='utf-8')
    return file


def prepare_config(project):
    source = read_source(project)
    make_partition_csv(project)
    result = config_rewrite(source)
    conf = project / CONFIG_NAME
    if conf.exists() and conf.read_text(encoding='utf-8') != result:
        print('INFO: odswiezam niezalezny sdkconfig N16R8 (bazowy sdkconfig pozostaje bez zmian)')
    conf.write_text(result, encoding='utf-8')
    return conf


def build_wsl(project):
    conf = prepare_config(project)
    if not (IDF / 'export.sh').exists() or not (MATTER / 'export.sh').exists():
        fail('Nie odnaleziono ESP-IDF v5.5.6 / ESP-Matter v15 SDK w WSL')
    shell = (
        'set -eo pipefail; '
        f'export ESP_MATTER_PATH="{MATTER}"; '
        f'source "{IDF}/export.sh" >/dev/null; '
        f'source "{MATTER}/export.sh" >/dev/null; '
        f'idf.py -B "{project/BUILD_NAME}" -DSDKCONFIG="{conf}" build'
    )
    cmd(['bash', '-lc', shell], cwd=project)


def partitions(blob):
    if len(blob) > 0x1000 or blob[:2] != b'\xaa\x50':
        fail('Nieprawidlowa tablica partycji N16R8')
    items=[]
    for pos in range(0,len(blob)-31,32):
        magic = blob[pos:pos+2]
        if magic in (b'\xeb\xeb', b'\xff\xff'):
            break
        if magic != b'\xaa\x50':
            fail(f'Bledny znacznik partycji przy {pos:#x}')
        typ,sub,off,size=struct.unpack_from('<BBII',blob,pos+2)
        name=blob[pos+12:pos+28].split(b'\0',1)[0].decode('ascii',errors='replace')
        if off+size>FLASH_BYTES:
            fail(f'{name}: partycja wychodzi poza 16MB')
        items.append((name,typ,sub,off,size))
    if not any(v[0]=='nvs' and v[1]==1 and v[3]==0x9000 and v[4]==0x10000 for v in items):
        fail('Brak oczekiwanej partycji NVS 0x9000 + 0x10000')
    if not any(v[0]=='phy_init' and v[1]==1 and v[3]==0x19000 for v in items):
        fail('Brak oczekiwanej partycji phy_init od 0x19000')
    if not any(v[0]=='factory' and v[1]==0 and v[2]==0 and v[3]==EXPECTED_FACTORY_OFFSET and v[4]==EXPECTED_FACTORY_SIZE for v in items):
        fail('Brak oczekiwanej partycji factory 0x20000 + 0x800000')
    regs=sorted((v[3],v[3]+v[4],v[0]) for v in items)
    for first,second in zip(regs,regs[1:]):
        if first[1]>second[0]:
            fail(f'Partycje nachodza na siebie: {first[2]} / {second[2]}')
    return items


def verify_build_config(project):
    conf = project / CONFIG_NAME
    content=conf.read_text(encoding='utf-8')
    needed=('CONFIG_ESPTOOLPY_FLASHSIZE_16MB=y','CONFIG_ESPTOOLPY_FLASHSIZE="16MB"',
            f'CONFIG_PARTITION_TABLE_CUSTOM_FILENAME="{PART_NAME}"',
            'CONFIG_SPIRAM_USE_MALLOC=y','CONFIG_HEAP_TRACING_OFF=y')
    for item in needed:
        if item not in content.splitlines():
            fail(f'Po kompilacji sdkconfig nie zawiera oczekiwanego ustawienia: {item}')
    if 'CONFIG_ESPTOOLPY_FLASHSIZE_32MB=y' in content or 'CONFIG_HEAP_TRACING_STANDALONE=y' in content:
        fail('Po kompilacji wystapila nieprawidlowa konfiguracja pamieci')
    # If build system ignored -DSDKCONFIG, its generated config would remain N32.
    cmake_file=project/BUILD_NAME/'CMakeCache.txt'
    if not cmake_file.is_file():
        fail('Brak CMakeCache.txt; kompilacja nie zakonczona')
    cache=cmake_file.read_text(encoding='utf-8',errors='replace')
    expected=str(conf)
    if not any(line.startswith('SDKCONFIG:') and line.endswith('='+expected) for line in cache.splitlines()):
        fail(f'Build nie korzysta z odrebnego sdkconfig N16R8: {expected}')


def combine(project,out):
    verify_build_config(project)
    build=project/BUILD_NAME
    blocks=[(BOOT_OFFSET,build/'bootloader/bootloader.bin','bootloader'),
            (TABLE_OFFSET,build/'partition_table/partition-table.bin','partition_table'),
            (APP_OFFSET,build/'esp_ot_br.bin','app')]
    loaded=[]
    for off,path,name in blocks:
        if not path.is_file():
            fail(f'Brak binariow po kompilacji: {path}')
        b=path.read_bytes()
        if len(b)==0:
            fail(f'Pusty binarny plik {path}')
        loaded.append((off,b,name))
        print(f'{name:<15} 0x{off:x}  bytes={len(b)}  sha256={digest(b)}')
    boot=loaded[0][1]; part=loaded[1][1];app=loaded[2][1]
    if boot[0]!=0xe9 or app[0]!=0xe9:
        fail('Niepoprawny magic obrazu ESP32-C5 (bootloader/app)')
    if boot[2]!=2 or (boot[3]>>4)!=4 or (boot[3]&15)!=15:
        fail(f'Naglowek bootloadera nie jest DIO/16MB/80MHz: {boot[:4].hex()}')
    if len(boot)>TABLE_OFFSET-BOOT_OFFSET:
        fail('Bootloader koliduje z tablica partycji')
    if len(part)>APP_OFFSET-TABLE_OFFSET:
        fail('Tablica partycji jest zbyt duza')
    p=partitions(part)
    print('PARTITIONS:',p)
    if len(app)>EXPECTED_FACTORY_SIZE:
        fail('Aplikacja przekracza dostepne 8MB factory')
    if APP_OFFSET+len(app)>FLASH_BYTES:
        fail('Aplikacja wychodzi poza 16MB')
    full=bytearray()
    for off,b,name in loaded:
        if len(full)>off:
            fail(f'Nakladanie fragmentow: {name}')
        full.extend(b'\xff'*(off-len(full)))
        full.extend(b)
    # No NVS or PHY data are inserted; full image initializes them to erased state.
    if any(x!=0xff for x in full[0x9000:0x20000]):
        fail('Nieoczekiwane niepuste dane w obszarze NVS/PHY')
    out.mkdir(parents=True,exist_ok=True)
    full_path=out/FULL_NAME
    app_path=out/APP_NAME
    full_path.write_bytes(full)
    app_path.write_bytes(app)
    reread=full_path.read_bytes()
    if len(reread)!=len(full) or any(reread[off:off+len(b)]!=b for off,b,_ in loaded):
        fail('Niespojne dane podczas weryfikacji zapisanego obrazu FULL')
    sha=digest(reread)
    manifest={
        'project':'Matter2Supla', 'version':'S7.17 HTTP PSRAM FIX1 Beta',
        'target':'ESP32-C5 N16R8', 'flash_bytes':FLASH_BYTES,'psram_bytes':8*1024*1024,
        'flash_mode':'dio','flash_frequency':'80m',
        'full_filename':FULL_NAME,'full_offset':'0x0','full_size_bytes':len(full),
        'full_sha256':sha,
        'app_filename':APP_NAME,'app_offset':'0x20000','app_sha256':digest(app),
        'segments':[{'name':name,'offset':f'0x{off:x}','bytes':len(blob),'sha256':digest(blob)} for off,blob,name in loaded],
        'partitions':[{'name':n,'type':t,'subtype':st,'offset':f'0x{o:x}','size':sz} for n,t,st,o,sz in p],
        'bootloader_flash_size_header':'16MB',
        'clean_install_overwrites_NVS':True,
        'test_status':'Built from S7.17 FIX1 sources; N16R8 hardware boot test not yet confirmed',
        'created_utc':dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
    }
    manifest_path=out/MANIFEST_NAME
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'\nBUILD OK: {full_path}\nSHA256: {sha}\nSIZE: {len(full)} B')
    print(f'APP ONLY: {app_path}\nAPP SHA256: {digest(app)}')
    print('UWAGA: FULL @0x0 nadpisze NVS: stracisz zapisane konfiguracje Wi-Fi/Matter/Thread/SUPLA!')
    return full_path,app_path,manifest_path


def publish(files):
    with tempfile.TemporaryDirectory(prefix='m2s-n16r8-publish-') as folder:
        dest=Path(folder)/'repo'
        cmd(['git','clone','--depth','1','--branch','main',REPO,str(dest)])
        branch=dest/'firmware'
        branch.mkdir(parents=True,exist_ok=True)
        for file in files:
            shutil.copy2(file,branch/file.name)
        scripts=dest/'scripts';scripts.mkdir(exist_ok=True)
        shutil.copy2(Path(__file__).resolve(),scripts/'M2S-BUILD-PUBLISH-FULL-N16R8.py')
        cmd(['git','-C',str(dest),'config','user.name','krzychunh'])
        cmd(['git','-C',str(dest),'config','user.email','143592416+krzychunh@users.noreply.github.com'])
        cmd(['git','-C',str(dest),'add','-f','--',f'firmware/{FULL_NAME}',f'firmware/{APP_NAME}'])
        cmd(['git','-C',str(dest),'add','--',f'firmware/{MANIFEST_NAME}','scripts/M2S-BUILD-PUBLISH-FULL-N16R8.py'])
        cmd(['git','-C',str(dest),'diff','--cached','--check'])
        if subprocess.run(['git','-C',str(dest),'diff','--cached','--quiet']).returncode==0:
            print('PUBLISH OK: pliki juz sa na GitHubie; nie utworzono nowego commita')
            return
        cmd(['git','-C',str(dest),'commit','-m','release: publish S7.17 HTTP PSRAM FIX1 ESP32-C5 N16R8 firmware'])
        cmd(['git','-C',str(dest),'push','origin','HEAD:refs/heads/main'])
        print('PUSH OK: https://github.com/krzychunh/Matter2Supla/tree/main/firmware')


def main():
    parser=argparse.ArgumentParser(description='Przygotowanie S7.17 HTTP PSRAM FIX1 N16R8 FULL od 0x0')
    parser.add_argument('--project',type=Path,default=PROJECT)
    parser.add_argument('--out',type=Path,default=OUT)
    parser.add_argument('--publish',action='store_true',help='Po pomyslnej kompilacji wyslij pliki na publiczne GitHub main')
    parser.add_argument('--self-test',action='store_true',help='Sprawdz konwersje konfiguracji bez kompilacji')
    args=parser.parse_args()
    if args.self_test:
        conf=read_source(args.project)
        converted=config_rewrite(conf)
        assert 'CONFIG_ESPTOOLPY_FLASHSIZE_16MB=y' in converted
        assert 'CONFIG_ESPTOOLPY_FLASHSIZE_32MB=y' not in converted
        print('SELF-TEST OK: ESP32-C5 / FIX1 / 16 MB / PSRAM 8MB; nic nie zmieniono')
        return
    project=args.project.resolve()
    build_wsl(project)
    artifacts=combine(project,args.out)
    if args.publish:
        publish(artifacts)
    else:
        print('TRYB LOKALNY: GitHub nie zostal zmieniony. Uzyj --publish dopiero po sprawdzeniu BUILD OK i SHA256.')


if __name__=='__main__':
    try:
        main()
    except (OSError,RuntimeError,subprocess.CalledProcessError,ValueError,AssertionError) as e:
        print(f'ERROR: {e}',file=sys.stderr)
        sys.exit(1)
