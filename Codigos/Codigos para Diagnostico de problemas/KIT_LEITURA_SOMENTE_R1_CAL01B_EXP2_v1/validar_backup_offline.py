#!/usr/bin/env python3
"""Validador OFFLINE e SOMENTE LEITURA para dump de flash ESP32 (CAL 01B EXP2).

Modos:
  python validar_backup_offline.py --tabela tabela_R1.bin --csv default.csv
  python validar_backup_offline.py --flash flash_R1_integral.bin --csv default.csv --littlefs littlefs_R1_segunda.bin

Nunca abre porta COM, nunca grava arquivos, nunca envia dados pela rede.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
from pathlib import Path
import struct
import sys

TABLE_OFFSET = 0x8000
TABLE_SIZE = 0x1000
FLASH_SIZE = 0x400000
PART = struct.Struct('<HBBII16sI')
TYPES = {'app': 0x00, 'data': 0x01}
DATA_SUBTYPES = {'ota':0, 'phy':1, 'nvs':2, 'coredump':3,
                 'nvs_keys':4, 'efuse':5, 'fat':0x81, 'spiffs':0x82, 'littlefs':0x83}
APP_SUBTYPES = {'factory':0, 'test':0x20, **{f'ota_{i}':0x10+i for i in range(16)}}


def expected_csv(p):
    out=[]
    with p.open('r', encoding='utf-8-sig', newline='') as f:
        for n, values in enumerate(csv.reader(f), 1):
            if not values or not values[0].strip() or values[0].lstrip().startswith('#'):
                continue
            if len(values) < 5: raise ValueError(f'CSV linha {n}: colunas insuficientes')
            name, ty, sub, off, size = (v.strip() for v in values[:5])
            if not (off and size): raise ValueError(f'CSV linha {n}: offsets automaticos nao suportados')
            if len(values)>5 and values[5].strip():
                raise ValueError(f'CSV linha {n}: flags nao suportados nesta versao')
            type_id=TYPES[ty.lower()]
            subtype=(APP_SUBTYPES if type_id==0 else DATA_SUBTYPES)[sub.lower()]
            out.append((name, type_id, subtype, int(off, 0), int(size, 0), 0))
    if not out: raise ValueError('CSV vazio')
    return out


def actual_table(raw):
    if len(raw)!=TABLE_SIZE:
        raise ValueError(f'Tabela lida tem {len(raw)} bytes, esperado {TABLE_SIZE}')
    entries=[]
    checksum='NAO_PRESENTE'
    for i in range(0, TABLE_SIZE, PART.size):
        item=raw[i:i+PART.size]
        magic,typ,sub,off,size,label,flags=PART.unpack(item)
        if magic==0xEBEB:
            if checksum!='NAO_PRESENTE': raise ValueError('Marcador MD5 duplicado')
            digest=hashlib.md5(raw[:i]).digest()
            if digest != item[16:32]:
                raise ValueError('MD5 da tabela invalido (marcador encontrado)')
            checksum='VALIDO'
            break
        if magic==0xFFFF:
            break
        if magic != 0x50AA:
            raise ValueError(f'Magic invalido na entrada {i//32}: 0x{magic:04X}')
        name=label.split(b'\x00',1)[0].decode('ascii')
        if not name or len(name)>15: raise ValueError(f'Nome de particao invalido em entrada {i//32}')
        if size==0 or off+size>FLASH_SIZE:
            raise ValueError(f'Particao {name} fora do limite esperado 4 MB')
        if flags!=0:
            raise ValueError(f'Particao {name} com flags 0x{flags:X} nao previstos')
        entries.append((name,typ,sub,off,size,flags))
    if not entries: raise ValueError('Tabela vazia ou invalida')
    if len(entries) != len(set(e[0] for e in entries)):
        raise ValueError('Rotulos de particao duplicados')
    ordered=sorted(entries,key=lambda e:e[3])
    for a,b in zip(ordered,ordered[1:]):
        if a[3]+a[4]>b[3]: raise ValueError(f'Particoes {a[0]} e {b[0]} se sobrepoem')
    return entries,checksum


def verify(a):
    want=expected_csv(a.csv)
    if a.tabela:
        tab=a.tabela.read_bytes()
        data=None
        print('MODO: verificacao preliminar da tabela (4096 bytes)')
    else:
        data=a.flash.read_bytes()
        if len(data)!=FLASH_SIZE:
            raise ValueError(f'Dump integral tem {len(data)} bytes, esperado {FLASH_SIZE}')
        tab=data[TABLE_OFFSET:TABLE_OFFSET+TABLE_SIZE]
        print(f'MODO: backup integral (4 MB) | SHA256={hashlib.sha256(data).hexdigest()}')
    current,md5_state=actual_table(tab)
    print(f'TABELA: SHA256={hashlib.sha256(tab).hexdigest()} | MD5={md5_state}')
    for name,ty,sub,off,size,flags in current:
        print(f'PARTICAO {name} tipo=0x{ty:02X}/0x{sub:02X} offset=0x{off:06X} tamanho=0x{size:06X} flags=0x{flags:X}')
    if current != want:
        print('RESULTADO=FALHA_LAYOUT: a tabela gravada nao coincide com o CSV da EXP2.')
        return 2
    print('RESULTADO_LAYOUT=COINCIDENTE')
    if a.tabela:
        print('PENDENTE: backup integral e leitura independente LittleFS')
        return 0
    part=next((e for e in current if e[0]=='spiffs' and e[1]==1),None)
    if not part: raise ValueError('Particao LittleFS rotulada spiffs nao localizada')
    start,size=part[3:5]
    fragment=data[start:start+size]
    print(f'LITTLEFS_REGIAO: {size} bytes | SHA256={hashlib.sha256(fragment).hexdigest()}')
    if all(x==0xff for x in fragment):
        print('RESULTADO=FALHA: area de LittleFS parece apagada (somente FF)')
        return 4
    if a.littlefs is None:
        print('RESULTADO=INCOMPLETO: falta segunda leitura independente do LittleFS')
        return 5
    secondary=a.littlefs.read_bytes()
    print(f'LITTLEFS_SEGUNDA: {len(secondary)} bytes | SHA256={hashlib.sha256(secondary).hexdigest()}')
    if len(secondary)!=size or secondary!=fragment:
        print('RESULTADO=FALHA_BACKUP: duas leituras do LittleFS divergiram!')
        return 3
    print('RESULTADO_BACKUP=COINCIDENTE_BYTE_A_BYTE')
    print('LIMITACAO: nao analisa arquivos/CRC dos ensaios, montagem LittleFS nem restauração fisica.')
    return 0


def main():
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--tabela',type=Path,help='read-flash 0x8000 0x1000')
    group.add_argument('--flash',type=Path,help='read-flash 0x0 0x400000')
    p.add_argument('--csv',type=Path,required=True,help='CSV de referencia da EXP2')
    p.add_argument('--littlefs',type=Path,help='read-flash 0x290000 0x160000')
    args=p.parse_args()
    if args.tabela and args.littlefs:
        p.error('--littlefs requer --flash')
    try:
        return verify(args)
    except (ValueError, OSError, KeyError, UnicodeDecodeError,struct.error) as exc:
        print('RESULTADO=FALHA: '+str(exc),file=sys.stderr)
        return 1

if __name__=='__main__':
    sys.exit(main())
