"""Check public GitHub releases and safely verify an Inno Setup update installer.

No GitHub token is ever stored in the app. The installer itself runs after the
main application closes; versioned settings/models are held in LocalAppData.
"""
from __future__ import annotations
import hashlib
import json
import os
import re
import subprocess
import tempfile
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from version import VERSION, REPOSITORY, CHANNEL

API='https://api.github.com/repos/'+REPOSITORY+'/releases/latest'
INSTALLER_NAME='CapCutAutoEditor_Setup.exe'
CHECKSUM_NAME=INSTALLER_NAME+'.sha256'

class UpdateError(RuntimeError):pass


def _download(url:str,limit:int=1_000_000_000)->bytes:
    if not url.startswith('https://'):
        raise UpdateError('Разрешена загрузка только по HTTPS')
    request=Request(url,headers={'User-Agent':'CapCutAutoEditor/'+VERSION,
                                 'Accept':'application/vnd.github+json'})
    with urlopen(request,timeout=40) as response:
        n=0
        chunks=[]
        while data:=response.read(1024*1024):
            n+=len(data)
            if n>limit:raise UpdateError('Файл обновления слишком большой')
            chunks.append(data)
    return b''.join(chunks)


def _version(s:str):
    m=re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)' ,s)
    if not m:raise UpdateError('Некорректный номер версии: '+s)
    return tuple(map(int,m.groups()))


def check_release():
    try:
        if CHANNEL=='preview':
            releases=json.loads(_download('https://api.github.com/repos/'+REPOSITORY+'/releases?per_page=100',8_000_000).decode('utf-8'))
            previews=[d for d in releases if d.get('prerelease') and not d.get('draft') and re.fullmatch(r'preview-v\d+\.\d+\.\d+',d.get('tag_name',''))]
            if not previews:return None
            doc=max(previews,key=lambda d:_version(d['tag_name'].removeprefix('preview-')))
        else:doc=json.loads(_download(API,2_000_000).decode('utf-8'))
    except Exception as exc:raise UpdateError('Не получилось проверить GitHub Releases: '+str(exc)) from exc
    tag=doc.get('tag_name','')
    if _version(tag.removeprefix('preview-'))<=_version(VERSION):return None
    assets={a['name']:a for a in doc.get('assets',[]) if 'name' in a}
    if INSTALLER_NAME not in assets or CHECKSUM_NAME not in assets:
        raise UpdateError('Новая версия найдена, но установщик или контрольная сумма отсутствует')
    for name in (INSTALLER_NAME,CHECKSUM_NAME):
        if not assets[name].get('browser_download_url','').startswith(
            'https://github.com/'+REPOSITORY+'/releases/download/'):
            raise UpdateError('Неверный адрес скачивания обновления')
    return {'tag':tag,'notes':doc.get('body','')[:2000],
            'installer':assets[INSTALLER_NAME]['browser_download_url'],
            'checksum':assets[CHECKSUM_NAME]['browser_download_url'],'size':assets[INSTALLER_NAME].get('size',0)}


def download_installer(release:dict,progress=None)->Path:
    expected_text=_download(release['checksum'],2048).decode('ascii').strip()
    match=re.search(r'\b([a-fA-F0-9]{64})\b',expected_text)
    if not match:raise UpdateError('Некорректный SHA256 в файле релиза')
    expected=match.group(1).lower()
    target=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'CapCutAutoEditor'/'updates'
    target.mkdir(parents=True,exist_ok=True)
    path=target/(release['tag']+'-'+INSTALLER_NAME)
    if path.is_file():
        with path.open('rb') as previous:
            cached=hashlib.file_digest(previous,'sha256').hexdigest()
        if cached==expected:
            if progress:progress(path.stat().st_size,path.stat().st_size)
            return path
        path.unlink()
    request=Request(release['installer'], headers={'User-Agent':'CapCutAutoEditor/'+VERSION})
    temp=path.with_suffix('.download')
    sha=hashlib.sha256()
    total=0
    try:
        with urlopen(request,timeout=60) as src, temp.open('wb') as dest:
            size=int(release.get('size') or src.headers.get('Content-Length') or 0)
            if progress:progress(0,size)
            while chunk:=src.read(1024*1024):
                total+=len(chunk)
                if total>1_500_000_000:
                    raise UpdateError('Установщик слишком большой')
                dest.write(chunk)
                sha.update(chunk)
                if progress:progress(total,size)
        if sha.hexdigest()!=expected:
            raise UpdateError('Контрольная сумма обновления не совпала. Установка отменена.')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path


def launch_installer(path:Path):
    if os.name!='nt':raise UpdateError('Автоустановка доступна только на Windows')
    if not path.is_file():raise UpdateError('Установщик не найден')
    # Runs per-user (not administrator) and recreates the Start Menu shortcut.
    args=[str(path),'/SILENT','/NORESTART','/CLOSEAPPLICATIONS','/NORESTARTAPPLICATIONS','/STUDIOUPDATE','/LOG='+str(path.parent/'installer.log')]
    if CHANNEL=='preview' and getattr(sys,'frozen',False):args.append('/DIR='+str(Path(sys.executable).resolve().parent))
    subprocess.Popen(args,cwd=str(path.parent))
