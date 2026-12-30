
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
 if($got -ne 'B734345A61602D00047671A0A6E4B15316E3FB9E78F275DE3F995AC034EE1E36'){throw 'CPS package checksum failed'}
 [void](New-Item -ItemType Directory -Path $stage)
 $arc=Join-Path $stage 'payload.zip'
 $fs=[IO.File]::Create($arc)
 try{$fs.Write($bytes,[int]($bytes.Length-8-$size),[int]$size)}finally{$fs.Dispose()}
 Add-Type -AssemblyName System.IO.Compression.FileSystem
 $files=Join-Path $stage 'files'
 [IO.Compression.ZipFile]::ExtractToDirectory($arc,$files)
 $install=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'HandiHam CPS'
 $exe=Join-Path $install 'HandiHam-CPS-RC2.4.exe'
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
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            