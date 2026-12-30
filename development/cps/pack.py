# SPDX-License-Identifier: MIT
import base64,hashlib,io,pathlib,struct,zipfile,sys
from pe_icon import add_icon
root=pathlib.Path(__file__).resolve().parent
base=root/'payload'
def zip_payload():
    f=io.BytesIO()
    with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(base.rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc':z.write(p,p.relative_to(base).as_posix())
    return f.getvalue()
def locate(b):
    m='-EncodedCommand '.encode('utf-16le')
    assert b.count(m)==1
    a=b.index(m)+len(m);e=a
    while e+1<len(b) and b[e+1]==0 and chr(b[e]) in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=':e+=2
    return a,e,base64.b64decode(b[a:e].decode('utf-16le'),validate=True).decode('utf-16le')
def build():
    data=zip_payload();h=hashlib.sha256(data).hexdigest().upper()
    stub=(root/'recovered'/'launcher-template.bin').read_bytes();a,e,old=locate(stub)
    s=r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
$stage=Join-Path ([IO.Path]::GetTempPath()) ('HandiHam-CPS-'+[Guid]::NewGuid().ToString('N'))
try {
 $src=$env:HANDIHAM_CONNECT_EXE
 $bytes=[IO.File]::ReadAllBytes($src)
 $size=[BitConverter]::ToInt64($bytes,$bytes.Length-8)
 if($size -le 0 -or $size -gt ($bytes.Length-8)){throw 'Invalid CPS package'}
 $sha=[Security.Cryptography.SHA256]::Create()
 try{$got=([BitConverter]::ToString($sha.ComputeHash($bytes,[int]($bytes.Length-8-$size),[int]$size))).Replace('-','')}finally{$sha.Dispose()}
 if($got -ne 'PAYLOAD_HASH'){throw 'CPS package checksum failed'}
 [void](New-Item -ItemType Directory -Path $stage)
 $arc=Join-Path $stage 'payload.zip'
 $fs=[IO.File]::Create($arc)
 try{$fs.Write($bytes,[int]($bytes.Length-8-$size),[int]$size)}finally{$fs.Dispose()}
 Add-Type -AssemblyName System.IO.Compression.FileSystem
 $files=Join-Path $stage 'files'
 [IO.Compression.ZipFile]::ExtractToDirectory($arc,$files)
 $install=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'HandiHam CPS'
 $exe=Join-Path $install 'HandiHam-CPS-RC2.5.exe'
 try{
  [void](New-Item -ItemType Directory -Force -Path $install)
  if(-not [StringComparer]::OrdinalIgnoreCase.Equals([IO.Path]::GetFullPath($src),$exe)){
   $tmp=Join-Path $install ([Guid]::NewGuid().ToString('N')+'.tmp')
   try{[IO.File]::WriteAllBytes($tmp,$bytes);if([IO.File]::Exists($exe)){[IO.File]::Replace($tmp,$exe,$null)}else{[IO.File]::Move($tmp,$exe)}}finally{if(Test-Path -LiteralPath $tmp){Remove-Item -LiteralPath $tmp -Force}}
  }
  $desktop=[Environment]::GetFolderPath('DesktopDirectory')
  if(Test-Path -LiteralPath $desktop){
   $shell=New-Object -ComObject WScript.Shell
   $link=$shell.CreateShortcut((Join-Path $desktop 'HandiHam CPS.lnk'))
   $link.TargetPath=$exe;$link.WorkingDirectory=$install;$link.Description='HandiHam CPS and Firmware Flasher';$link.IconLocation=$exe+',0';$link.Save()
  }
 }catch{[void][Windows.Forms.MessageBox]::Show(('CPS can run, but the shortcut could not be installed: '+$_.Exception.Message),'HandiHam CPS')}
 & (Join-Path $files 'desktop\Start-Desktop.ps1')
}catch{[void][Windows.Forms.MessageBox]::Show(('HandiHam CPS stopped: '+$_.Exception.Message),'HandiHam CPS');exit 1}
finally{if(Test-Path -LiteralPath $stage){Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue}}
""".replace('PAYLOAD_HASH',h).replace('desktop\\Start','desktop\\Start')
    assert len(s)<=len(old),(len(s),len(old))
    s=s.ljust(len(old));encoded=base64.b64encode(s.encode('utf-16le')).decode().encode('utf-16le')
    assert len(encoded)==e-a
    out=root.parent/'HandiHam-CPS-RC2.5-Setup.exe'
    patched=add_icon(stub[:a]+encoded+stub[e:],(base/'desktop'/'HandiHam-DM32-Caduceus.ico').read_bytes())
    out.write_bytes(patched+data+struct.pack('<Q',len(data)))
    b=out.read_bytes();size=struct.unpack('<Q',b[-8:])[0];assert size==len(data);a2,e2,got=locate(b[:-8-size]);assert got==s and h in got
    with zipfile.ZipFile(io.BytesIO(b[-8-size:-8])) as z:
        assert z.testzip() is None
        for n in z.namelist():assert z.read(n)==(base/n).read_bytes()
        print('Verified PE payload:',len(z.namelist()),'files',out.stat().st_size,'bytes SHA256',hashlib.sha256(b).hexdigest())
    (root/'installer-script.ps1').write_text(s,encoding='utf-8')
if __name__=='__main__':build()
