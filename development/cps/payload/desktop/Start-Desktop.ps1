# SPDX-License-Identifier: MIT
# Native HandiHam CPS - Windows Forms; no browser or embedded web engine.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
$root=Split-Path $PSScriptRoot -Parent
$python=Join-Path $root 'runtime\python.exe'
$backend=Join-Path $root 'app\cps_native.py'
$work=Join-Path ([IO.Path]::GetTempPath()) ('HandiHam-CPS-'+[Guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $work)
$script:baseline=Join-Path $work 'baseline.bin'
$script:current=Join-Path $work 'current.bin'
$script:json=Join-Path $work 'view.json'
$script:edited=Join-Path $work 'edited.json'
$script:desired=Join-Path $work 'desired.bin'
$script:live=$false
$script:loaded=$false
$script:busy=$false
$script:dirty=$false
$script:gridDirty=$false
$script:undo=New-Object 'System.Collections.Generic.Stack[string]'
$script:redo=New-Object 'System.Collections.Generic.Stack[string]'
$script:loading=$false
$script:uiFont=13
$script:portRead=''
$script:firmwareRead=''
$sounds=@('1 - Triple beeps','2 - Alternating siren','3 - Rapid high beeps','4 - Low/high long tones','5 - Double long beeps','6 - Rising chime','7 - Falling chime','8 - Long single tone','9 - Short-short-long','10 - High/low warble')
$selCols=@('Slot','Type','Tones Hz','Durations ms','RX','TX','Gate audio','Sound','Volume %','Reset','Timeout sec','All-call Hz','All-call sec','All-call sound','All-call TX')
$script:ctcssTones=@('67.0','69.3','71.9','74.4','77.0','79.7','82.5','85.4','88.5','91.5','94.8','97.4','100.0','103.5','107.2','110.9','114.8','118.8','123.0','127.3','131.8','136.5','141.3','146.2','151.4','156.7','159.8','162.2','165.5','167.9','171.3','173.8','177.3','179.9','183.5','186.2','189.9','192.8','196.6','199.5','203.5','206.5','210.7','218.1','225.7','229.1','233.6','241.8','250.3','254.1')
$script:dcsCodes=@('023','025','026','031','032','036','043','047','051','053','054','065','071','072','073','074','114','115','116','122','125','131','132','134','143','145','152','155','156','162','165','172','174','205','212','223','225','226','243','244','245','246','251','252','255','261','263','265','266','271','274','306','311','315','325','331','332','343','346','351','356','364','365','371','411','412','413','423','431','432','445','446','452','454','455','462','464','465','466','503','506','516','523','526','532','546','565','606','612','624','627','631','632','654','662','664','703','712','723','731','732','734','743','754')
$script:tabs=[ordered]@{
 'Radio'=@('Callsign','DMR ID','P25 Unit ID','Boot line 1','Boot line 2','TeamTrack','Group hang','Private hang','ARS server','IP gateway','Call end tone','TOT warning tone','Battery tone','TX deny tone')
 'Channels'=@('Slot','Name','Mode','RX MHz','TX MHz','RX only','Subscriber ID override','SelCall banks','SelCall TX bank','Power','Bandwidth','RX tone','TX tone','CC','TS','Contact','RX list','APRS','Bank','RIC','Baud','Monitor all','Use RIC banks','RX code','TX code','P25 squelch','NXDN rate','URCALL','RPT1','RPT2','Timeout seconds','Zone scan skip','All scan skip','VOX','Squelch','No beep','No eco','Direct mode','Roam')
 'Zones'=@('Slot','Name','Channel slots')
 'Contacts'=@('Slot','Name','ID','Type','TS override')
 'RX Groups'=@('Slot','Name','Contact slots')
 'DTMF Contacts'=@('Slot','Name','Code')
 'APRS'=@('Slot','Name','SSID','TX MHz','Path 1','Path 2','Latitude','Longitude','Fixed position','300 baud','QSY','Silent','Ambiguity','Symbol table','Symbol','Comment')
 'Background Paging'=@('Enabled','Frequency MHz','Baud','Monitor all','Repeat','Volume %','Smart watch','Bank 1','Bank 2','Bank 3')
 'Paging RICs'=@('Slot','Bank','Enabled','RIC','Label','Sound','Repeat','Format F0','Format F1','Format F2','Format F3')
 'TeamTrack'=@('Slot','Allowed channel')
 'Selective Call'=$selCols
 'Inline SelCall'=$selCols
 'Talkgroup Banks'=@('Slot','Name','Members')
}
$hints=@{
 'Radio'='Independent DMR ID and P25 Unit ID (decimal). Blank/0 P25 ID falls back to DMR ID. Channel ID overrides take precedence; clear overrides to use the radio-wide IDs. TeamTrack allowlist is on its own tab. Use Startup image and text to personalize the boot screen.'
 'Channels'='Add using a free slot. RX/TX in MHz. Subscriber ID override: blank/0 uses the radio-wide ID (or system ID for trunking). Mode: FM, DMR, SelCall, POCSAG, P25, NXDN, YSF, D-STAR, AM or dPMR. SelCall banks: comma-separated slots 1-6; TX bank 0 for no tone TX. Mode-specific codes: hexadecimal NAC for P25, numeric RAN for NXDN, DG-ID for YSF. POCSAG memories: 512 (RC1), 1200 or 2400. All call (any RIC) includes tone-only pages on RC1. Use Edit details (Ctrl+Enter) for categorized settings, including RX/TX tones, NACs, IDs and contacts.'
 'Contacts'='Contact slots 1–1024; type Group, Private or All; TS override 0 (none), 1 or 2.'
 'Zones'='Select a zone and choose Edit members (Ctrl+Enter). Search available channels by name or number, add or remove, and arrange them in radio order.'
 'RX Groups'='Select a receive group and choose Edit members (Ctrl+Enter). Search named group contacts, add/remove and reorder. Extended P25 lists are preserved.'
 'DTMF Contacts'='DTMF memories 1–63. Enter 1–16 digits, A–D, * or #.'
 'APRS'='APRS configurations 1–8; select the corresponding configuration slot on a channel. Use CALL-SSID for paths and decimal coordinates.'
 'Background Paging'='Background paging: 512 / 1200 / 2400. Enable any combination of three RIC banks on this frequency. All call bypasses RIC filtering.'
 'Paging RICs'='RC2: 3 banks of 20 RICs (60 total). Enable a slot, enter RIC 0–2097151, optional label (15 characters), sound and repeat. Label appears on tone-only pages. Format F0–F3: Function default retains old decoding; select Alphanumeric for text sent on F0 (e.g. RIC 13001). Overrides require RC2P firmware.'
 'TeamTrack'='Enable TeamTrack on the Radio tab. Choose up to ten transmit-enabled amateur simplex FM memories. On the radio, select that memory, then Join channel team. Direct APRS only; no digipeater path.'
 'Selective Call'='Select 2-tone or 5-tone; enter matching comma-separated frequencies (Hz) and durations (ms). Assign banks on the Channels tab (mode SelCall). Optional all-call: 300–3000 Hz, 6–30 seconds. TX is opt-in.'
 'Inline SelCall'='Older per-channel tone records. Slot is the channel number. Edit the existing sequence here, or assign shared banks on Channels. No new inline rows.'
 'Talkgroup Banks'='Ten banks maximum. Members: G:91:Worldwide; P:123456:Name. Assign bank slot in a conventional DMR channel. Total settings are limited to 4 KB.'
}
$form=New-Object Windows.Forms.Form
$form.Icon=New-Object Drawing.Icon((Join-Path $root 'desktop\HandiHam-DM32-Caduceus.ico'))
$form.ShowIcon=$true
$form.Text='HandiHam CPS | DM32UV RC2.6 | CPS and Firmware Flasher'
$form.StartPosition='CenterScreen'
$form.Width=1240;$form.Height=800;$form.MinimumSize=New-Object Drawing.Size(850,560)
$form.AutoScaleMode='Dpi';$form.Font=New-Object Drawing.Font('Segoe UI',$script:uiFont)
$form.KeyPreview=$true
$form.AccessibleName='HandiHam native codeplug editor'
$menu=New-Object Windows.Forms.MenuStrip
$menu.Font=$form.Font
function New-MenuItem($parent,$text,$shortcut,$handler){
 $item=New-Object Windows.Forms.ToolStripMenuItem
 $item.Text=$text
 if($shortcut){$item.ShortcutKeys=$shortcut}
 $item.Add_Click($handler)
 [void]$parent.DropDownItems.Add($item)
 return $item
}
$file=New-Object Windows.Forms.ToolStripMenuItem;$file.Text='&File'
$radioMenu=New-Object Windows.Forms.ToolStripMenuItem;$radioMenu.Text='&Radio'
$editMenu=New-Object Windows.Forms.ToolStripMenuItem;$editMenu.Text='&Edit'
$viewMenu=New-Object Windows.Forms.ToolStripMenuItem;$viewMenu.Text='&View'
[void]$menu.Items.Add($file);[void]$menu.Items.Add($editMenu);[void]$menu.Items.Add($radioMenu);[void]$menu.Items.Add($viewMenu)
$toolbar=New-Object Windows.Forms.FlowLayoutPanel
$toolbar.Dock='Top';$toolbar.AutoSize=$true;$toolbar.WrapContents=$true
$toolbar.Padding=New-Object Windows.Forms.Padding(8)
$portlabel=New-Object Windows.Forms.Label;$portlabel.Text='COM port:';$portlabel.AutoSize=$true;$portlabel.Margin=New-Object Windows.Forms.Padding(4,10,4,4)
$port=New-Object Windows.Forms.ComboBox;$port.Width=140;$port.DropDownStyle='DropDown';$port.AccessibleName='COM port'
$toolbar.Controls.Add($portlabel);$toolbar.Controls.Add($port)
function Add-Button($caption,$action){
 $b=New-Object Windows.Forms.Button;$b.Text=$caption;$b.AccessibleName=$caption;$b.AutoSize=$true;$b.Padding=New-Object Windows.Forms.Padding(6,4,6,4)
 $b.Add_Click($action);$toolbar.Controls.Add($b);return $b
}
$status=New-Object Windows.Forms.Label;$status.Dock='Bottom';$status.AutoSize=$false;$status.Height=38
$status.BackColor=[Drawing.SystemColors]::ControlDarkDark;$status.ForeColor=[Drawing.Color]::White
$status.Text='Ready. Read an HandiHam radio or open a compatible BIN file.';$status.TextAlign='MiddleLeft';$status.Padding=New-Object Windows.Forms.Padding(8)
$status.AccessibleName='Status'
$tabcontrol=New-Object Windows.Forms.TabControl;$tabcontrol.Multiline=$true;$tabcontrol.Dock='Fill';$tabcontrol.AccessibleName='Codeplug sections'
$grids=@{}
$script:memberCatalog=@{'Zones'=@{};'RX Groups'=@{}}
$script:zoneCapacity=80
$script:protectedRxGroups=@()
$recordTables=@('Channels','Zones','Contacts','RX Groups','DTMF Contacts','APRS','Paging RICs','Selective Call','TeamTrack','Talkgroup Banks')
foreach($section in $script:tabs.Keys){
 $page=New-Object Windows.Forms.TabPage;$page.Text=$section;$page.Padding=New-Object Windows.Forms.Padding(8)
 $hint=New-Object Windows.Forms.Label;$hint.Text=$hints[$section];$hint.Dock='Top';$hint.AutoSize=$false;$hint.Height=66
 $hint.AccessibleName=$section+' instructions'
 $g=New-Object Windows.Forms.DataGridView
 $g.Dock='Fill';$g.AccessibleName=$section+' table';$g.AutoSizeColumnsMode='None';$g.AutoSizeRowsMode='None'
 $g.RowTemplate.Height=32;$g.AllowUserToDeleteRows=$false;$g.AllowUserToResizeRows=$false
 $g.AllowUserToAddRows=$section -in @('Channels','Contacts','Zones','RX Groups','Talkgroup Banks','APRS','DTMF Contacts')
 $g.SelectionMode='CellSelect';$g.MultiSelect=$true;$g.EditMode='EditOnKeystrokeOrF2'
 $g.BackgroundColor=[Drawing.SystemColors]::Window;$g.ForeColor=[Drawing.SystemColors]::WindowText
 $g.RowHeadersWidth=35;$g.ColumnHeadersHeight=40;$g.ColumnHeadersHeightSizeMode='DisableResizing'
 foreach($column in $script:tabs[$section]){
  $choices=$null
  if($column -eq 'Baud' -and $section -in @('Background Paging','Channels')){$choices=if($section -eq 'Background Paging'){@('512','1200','2400')}else{@('','512','1200','2400','Invalid')}}
  elseif($column -eq 'Sound' -or $column -eq 'All-call sound'){$choices=$sounds}
  elseif($section -eq 'Paging RICs' -and $column -like 'Format F?'){$choices=@('Function default','Alphanumeric','Numeric','Tone only')}
  elseif($section -eq 'Paging RICs' -and $column -eq 'Repeat'){$choices=@('Default','Yes','No')}
  elseif($section -in @('Selective Call','Inline SelCall') -and $column -eq 'Type'){$choices=@('Disabled','2-tone','5-tone','Unsupported (preserved)')}
  elseif($section -in @('Selective Call','Inline SelCall') -and $column -eq 'Reset'){$choices=@('Manual','Carrier drop','Timeout')}
  elseif($section -in @('Selective Call','Inline SelCall') -and $column -eq 'Volume %'){$choices=@('100','30','60','0')}
  elseif($section -eq 'Channels' -and $column -eq 'Mode'){$choices=@('FM','DMR','SelCall','POCSAG','P25','NXDN','YSF','D-STAR','AM','dPMR','DMR Tier III','P25 Trunk','M17','NXDN-S')}
  elseif($section -eq 'TeamTrack' -and $column -eq 'Allowed channel'){$choices=@('None')}
  elseif($column -eq 'P25 squelch'){$choices=@('','Normal','Selective')}
  elseif($column -eq 'CC'){$choices=@(0..15 | ForEach-Object {[string]$_})}
  elseif($column -eq 'TS'){$choices=@('1','2')}
  elseif($column -eq 'Bandwidth'){$choices=@('12.5','25')}
  elseif($column -eq 'Power'){$choices=@(0..10 | ForEach-Object {[string]$_})}
  elseif($column -eq 'TS override'){$choices=@('0','1','2')}
  elseif($section -eq 'Contacts' -and $column -eq 'Type'){$choices=@('Group','Private','All')}
  elseif($column -in @('Zone scan skip','All scan skip','VOX','No beep','No eco','Direct mode','Roam','Call end tone','TOT warning tone','Battery tone','TX deny tone','TeamTrack','Enabled','RX only','RX','TX','Gate audio','All-call TX','Monitor all','Repeat','Smart watch','Bank 1','Bank 2','Bank 3','Use RIC banks')){$choices=@('','Yes','No')}
  if($null -ne $choices){
   $c=New-Object Windows.Forms.DataGridViewComboBoxColumn
   $c.DisplayStyle='ComboBox'
   foreach($choice in $choices){[void]$c.Items.Add($choice)}
  }else{$c=New-Object Windows.Forms.DataGridViewTextBoxColumn}
  $c.Name=$column;$c.HeaderText=switch($column){'Monitor all'{'All call (any RIC)'} 'RX code'{'RX NAC / RAN / DG-ID'} 'TX code'{'TX NAC / RAN / DG-ID'} 'RX tone'{'RX CTCSS / DCS'} 'TX tone'{'TX CTCSS / DCS'} default{$column}}
  $c.SortMode='NotSortable';$c.Width=125
  if($column -eq 'Slot'){$c.Width=75}
  if($section -eq 'Paging RICs' -and $column -in @('Slot','Bank')){$c.ReadOnly=$true;$c.Width=75}
  if($column -in @('Label','P25 Unit ID','Subscriber ID override','RX tone','TX tone','RX code','TX code')){$c.Width=195}
  if($column -in @('Name','Mode','Callsign','Boot line 1','Boot line 2','URCALL','RPT1','RPT2','Monitor all')){$c.Width=180}
  if($column -eq 'Allowed channel'){$c.Width=420}
  if($column -in @('Sound','All-call sound')){$c.Width=245}
  if($column -in @('Tones Hz','Durations ms')){$c.Width=255}
  if($column -in @('Members','Channel slots','Contact slots')){$c.Width=520}
  if($section -in @('Zones','RX Groups') -and $column -in @('Channel slots','Contact slots')){$c.HeaderText='Members (in order)';$c.ReadOnly=$true;$c.AutoSizeMode='Fill';$c.MinimumWidth=350;$c.DefaultCellStyle.WrapMode='True'}
  [void]$g.Columns.Add($c)
 }
 $g.Tag=$section
 $g.Add_CellValueChanged({param($sender,$ev)
  if(-not $script:loading){
   $script:dirty=$true;$script:gridDirty=$true
   if($sender.Tag -in @('Channels','Contacts')){Refresh-MemberCatalog}
  }
 })
 if($section -in @('Zones','RX Groups')){
  $g.AutoSizeRowsMode='AllCellsExceptHeaders'
  $g.Add_CellFormatting({param($sender,$ev)
   if($ev.RowIndex -lt 0 -or $ev.ColumnIndex -lt 0){return}
   if($sender.Columns[$ev.ColumnIndex].Name -notin @('Channel slots','Contact slots')){return}
   $catalog=$script:memberCatalog[[string]$sender.Tag]
   $labels=@(foreach($id in ([string]$ev.Value -split ',')){
    $id=$id.Trim();if(-not $id){continue}
    if($catalog.ContainsKey($id)){$catalog[$id]}else{'Missing slot '+$id}
   })
   $ev.Value=$labels -join '; ';$ev.FormattingApplied=$true
  })
  $g.Add_CellDoubleClick({param($sender,$ev) if($ev.RowIndex -ge 0 -and $script:loaded){Invoke-RecordAction 'details'}})
 }
 $g.Add_DataError({param($sender,$e) $e.ThrowException=$false; $status.Text='A stored setting is not an available RC1 choice. It is preserved until edited.'})
 $g.Add_UserAddedRow({if(-not $script:loading){$script:dirty=$true;$script:gridDirty=$true}})
 $page.Controls.Add($g)
 if($section -in @('Paging RICs','Selective Call','Inline SelCall')){
  $preview=New-Object Windows.Forms.Button
  $preview.Dock='Top';$preview.Height=38;$preview.Text='Preview selected &sound';$preview.AccessibleName='Preview selected firmware alert sound'
  $preview.Tag=$g
  $preview.Add_Click({param($sender,$eventArgs)
   try{
    $grid=$sender.Tag
    if($null -eq $grid.CurrentRow){return}
    $column=if($grid.CurrentCell.OwningColumn.Name -eq 'All-call sound'){'All-call sound'}else{'Sound'}
    $value=[string]$grid.CurrentRow.Cells[$column].Value
    if($value -notmatch '^(10|[1-9]) - '){throw 'Select a sound first.'}
    $wave=Join-Path $root ('desktop\alerts\pager'+$Matches[1]+'.wav')
    if($script:player){$script:player.Stop();$script:player.Dispose()}
    $script:player=New-Object Media.SoundPlayer($wave);$script:player.Play()
   }catch{Show-Error $_}
  })
  $page.Controls.Add($preview)
 }
 if($section -eq 'Radio'){
  $details=New-Object Windows.Forms.Button;$details.Dock='Top';$details.Height=38;$details.Text='Edit &radio settings (Ctrl+Enter)';$details.AccessibleName='Edit radio settings including DMR and P25 IDs';$details.Tag=$g
  $details.Add_Click({param($sender,$ev) Invoke-RecordAction 'details'})
  $startup=New-Object Windows.Forms.Button;$startup.Dock='Top';$startup.Height=42;$startup.Text='Start&up image and text';$startup.AccessibleName='Edit startup image and boot text'
  $startup.Add_Click({Edit-Startup});$page.Controls.Add($startup)

  $page.Controls.Add($details)
 }
 if($section -in $recordTables){
  $bar=New-Object Windows.Forms.FlowLayoutPanel
  $bar.Dock='Top';$bar.AutoSize=$true;$bar.WrapContents=$true
  foreach($act in @(@('Edit details','details'),@('Add / Insert','insert'),@('Duplicate','duplicate'),@('Delete','delete'),@('Move up','up'),@('Move down','down'),@('Renumber','renumber'),@('Undo','undo'),@('Redo','redo'),@('Bulk edit','bulk'))){
   $button=New-Object Windows.Forms.Button;$button.Text=if($section -in @('Zones','RX Groups') -and $act[1] -eq 'details'){'Edit members'}else{$act[0]};$button.AccessibleName=($section+' '+$button.Text);$button.Tag=$act[1];$button.AutoSize=$true
   $button.Add_Click({param($sender,$ev) Invoke-RecordAction ([string]$sender.Tag)})
   $bar.Controls.Add($button)
  }
  $searchLabel=New-Object Windows.Forms.Label;$searchLabel.Text='Find:';$searchLabel.AutoSize=$true
  $search=New-Object Windows.Forms.TextBox;$search.Width=170;$search.AccessibleName=($section+' find text');$search.Tag=$g
  $search.Add_KeyDown({param($sender,$ev) if($ev.KeyCode -eq 'Enter'){Find-Row $sender.Tag $sender.Text;$ev.Handled=$true;$ev.SuppressKeyPress=$true}})
  $find=New-Object Windows.Forms.Button;$find.Text='Find next';$find.AccessibleName='Find next matching record';$find.Tag=$search;$find.AutoSize=$true
  $find.Add_Click({param($sender,$ev) Find-Row $sender.Tag.Tag $sender.Tag.Text})
  $bar.Controls.Add($searchLabel);$bar.Controls.Add($search);$bar.Controls.Add($find);$page.Controls.Add($bar)
  $ctx=New-Object Windows.Forms.ContextMenuStrip
  foreach($act in @(@('Edit details','details'),@('Add / Insert','insert'),@('Duplicate','duplicate'),@('Delete selected records','delete'),@('Move up','up'),@('Move down','down'),@('Renumber','renumber'),@('Bulk edit','bulk'),@('Undo','undo'),@('Redo','redo'))){
   $item=New-Object Windows.Forms.ToolStripMenuItem;$item.Text=if($section -in @('Zones','RX Groups') -and $act[1] -eq 'details'){'Edit members'}else{$act[0]};$item.Tag=$act[1]
   $item.Add_Click({param($sender,$ev) Invoke-RecordAction ([string]$sender.Tag)})
   [void]$ctx.Items.Add($item)
  }
  $g.ContextMenuStrip=$ctx
  $g.Add_CellMouseDown({param($sender,$ev) if($ev.Button -eq 'Right' -and $ev.RowIndex -ge 0 -and $ev.ColumnIndex -ge 0 -and -not $sender.Rows[$ev.RowIndex].Cells[$ev.ColumnIndex].Selected){$sender.ClearSelection();$sender.CurrentCell=$sender.Rows[$ev.RowIndex].Cells[$ev.ColumnIndex]}})
  $g.Add_KeyDown({param($sender,$ev) if($ev.KeyCode -eq 'Delete' -and -not $sender.IsCurrentCellInEditMode){$ev.Handled=$true;$ev.SuppressKeyPress=$true;Invoke-RecordAction 'delete'}})
 }
 $page.Controls.Add($hint);$tabcontrol.TabPages.Add($page)
 $grids[$section]=$g
}
function Refresh-TeamChoices {
 $g=$grids['TeamTrack'];if($null -eq $g){return}
 $col=$g.Columns['Allowed channel']
 $current=@('None')
 foreach($row in $g.Rows){if($row.Cells['Allowed channel'].Value){$current += [string]$row.Cells['Allowed channel'].Value}}
 foreach($row in $grids['Channels'].Rows){
  if($row.IsNewRow){continue}
  if([string]$row.Cells['Mode'].Value -ne 'FM' -or [string]$row.Cells['RX only'].Value -ne 'No'){continue}
  $rx=0.0;$tx=0.0
  if(-not [double]::TryParse([string]$row.Cells['RX MHz'].Value,[Globalization.NumberStyles]::Float,[Globalization.CultureInfo]::InvariantCulture,[ref]$rx)){continue}
  if(-not [double]::TryParse([string]$row.Cells['TX MHz'].Value,[Globalization.NumberStyles]::Float,[Globalization.CultureInfo]::InvariantCulture,[ref]$tx)){continue}
  if($rx -ne $tx -or -not (($rx -ge 144 -and $rx -le 148) -or ($rx -ge 420 -and $rx -le 450))){continue}
  if([string]$row.Cells['Slot'].Value -match '^\d+$'){$current += ([string]$row.Cells['Slot'].Value+' - '+[string]$row.Cells['Name'].Value)}
 }
 foreach($choice in ($current | Select-Object -Unique)){if(-not $col.Items.Contains($choice)){[void]$col.Items.Add($choice)}}
}
$tabcontrol.Add_SelectedIndexChanged({if($tabcontrol.SelectedTab.Text -eq 'TeamTrack'){Refresh-TeamChoices}})
function Show-Error($msg){[void][Windows.Forms.MessageBox]::Show($form,[string]$msg,'HandiHam CPS',[Windows.Forms.MessageBoxButtons]::OK,[Windows.Forms.MessageBoxIcon]::Error);$status.Text='Stopped: '+([string]$msg -split "`r?`n")[0]}
function Confirm-Discard {
 if(-not $script:dirty){return $true}
 return ([Windows.Forms.MessageBox]::Show($form,'Discard unsaved changes?','HandiHam CPS','YesNo','Warning') -eq 'Yes')
}
function Arg([string]$s){
 # Windows process argv: paths used by the app have no quotes and no trailing slash.
 if($s.Contains('"')){throw 'Invalid quote in argument'}
 return '"'+$s+'"'
}
function Run-Backend([string[]]$args2,[string]$message,[string]$progressLog=''){
 if($script:busy){throw 'Another operation is running'}
 $script:busy=$true;$form.UseWaitCursor=$true;$toolbar.Enabled=$false;$menu.Enabled=$false;$tabcontrol.Enabled=$false
 $status.Text=$message;$form.Refresh()
 try{
  $psi=New-Object Diagnostics.ProcessStartInfo
  $psi.FileName=$python;$psi.Arguments='-X utf8 '+((@($backend)+$args2 | ForEach-Object {Arg $_}) -join ' ')
  $psi.WorkingDirectory=Join-Path $root 'app';$psi.UseShellExecute=$false;$psi.CreateNoWindow=$true
  $psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true;$psi.StandardOutputEncoding=[Text.Encoding]::UTF8;$psi.StandardErrorEncoding=[Text.Encoding]::UTF8
  $psi.EnvironmentVariables['PYTHONIOENCODING']='utf-8'
  $p=[Diagnostics.Process]::Start($psi);$ot=$p.StandardOutput.ReadToEndAsync();$et=$p.StandardError.ReadToEndAsync()
  while(-not $p.HasExited){
   [Windows.Forms.Application]::DoEvents();Start-Sleep -Milliseconds 80
   if($progressLog -and (Test-Path -LiteralPath $progressLog)){
    try{$last=Get-Content -LiteralPath $progressLog -Tail 1 -Encoding UTF8 -ErrorAction Stop;if($last){$status.Text=[string]$last}}catch{}
   }
  }
  $p.WaitForExit();$result=$ot.Result;$err=$et.Result;$rc=$p.ExitCode;$p.Dispose()
  if($rc -ne 0){throw ($err+"`n"+$result).Trim()}
  if($result){$status.Text=($result.Trim() -split "`n")[-1]}else{$status.Text='Complete'}
  return $result
 }finally{$script:busy=$false;$form.UseWaitCursor=$false;$toolbar.Enabled=$true;$menu.Enabled=$true;$tabcontrol.Enabled=$true}
}
function Load-View {
 [void](Run-Backend @('view',$script:current,$script:json) 'Decoding HandiHam codeplug...')
 $data=Get-Content -LiteralPath $script:json -Raw -Encoding UTF8 | ConvertFrom-Json
 $script:loading=$true
 try{
  foreach($section in $script:tabs.Keys){
   $g=$grids[$section];$g.Rows.Clear()
   foreach($r in @($data.$section)){
    if($null -eq $r){continue}
    $values=@(foreach($c in $script:tabs[$section]){if($g.Columns[$c] -is [Windows.Forms.DataGridViewComboBoxColumn] -and -not $g.Columns[$c].Items.Contains([string]$r.$c)){[void]$g.Columns[$c].Items.Add([string]$r.$c)};[string]$r.$c})
    $i=$g.Rows.Add([object[]]$values)
    if($g.Columns.Contains('Slot')){$g.Rows[$i].Cells['Slot'].ReadOnly=$true}
   }
  }
  $grids['Talkgroup Banks'].ReadOnly=-not $data._bankeditable
  $grids['Selective Call'].ReadOnly=-not $data._seleditable
  $grids['Paging RICs'].ReadOnly=-not $data._pagereditable
  $script:zoneCapacity=[int]$data._zone_capacity
  if($script:zoneCapacity -notin @(16,80)){$script:zoneCapacity=80}
  $script:protectedRxGroups=@($data._protected_rx_groups)
  Refresh-MemberCatalog
  Refresh-TeamChoices
  $script:loaded=$true;$script:dirty=$false;$script:gridDirty=$false
  $status.Text='Loaded | '+$data.Channels.Count+' channels | '+$data.Contacts.Count+' contacts | Settings: '+$data._kv+$(if($data._bankeditable){''}else{' | Legacy bank data preserved'})
 }finally{$script:loading=$false}
}
function Export-Edits {
 if(-not $script:loaded){throw 'Read a radio or open a file first'}
 $model=[ordered]@{}
 foreach($section in $script:tabs.Keys){
  $g=$grids[$section];[void]$g.EndEdit()
  $rows=New-Object System.Collections.Generic.List[object]
  foreach($row in $g.Rows){
   if($row.IsNewRow){continue}
   $obj=[ordered]@{}
   foreach($c in $script:tabs[$section]){$obj[$c]=[string]$row.Cells[$c].Value}
   if($obj.Contains('Slot') -and [string]::IsNullOrWhiteSpace($obj['Slot'])){
    if(@($obj.Values|Where-Object{$_ -ne ''}).Count -gt 0){throw "$section has a row without a slot number"}
    continue
   }
   $rows.Add($obj)
  }
  $model[$section]=@($rows.ToArray())
 }
 $model|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $script:edited -Encoding UTF8
 [void](Run-Backend @('apply',$script:current,$script:edited,$script:desired) 'Validating and encoding edits...')
}
function Refresh-MemberCatalog {
 $z=@{};$rx=@{}
 foreach($r in $grids['Channels'].Rows){
  if($r.IsNewRow){continue}
  $id=[string]$r.Cells['Slot'].Value
  if($id -match '^[1-9][0-9]*$'){$z[$id]=$id+' - '+[string]$r.Cells['Name'].Value}
 }
 foreach($r in $grids['Contacts'].Rows){
  if($r.IsNewRow){continue}
  $id=[string]$r.Cells['Slot'].Value
  if($id -match '^[1-9][0-9]*$'){$rx[$id]=$id+' - '+[string]$r.Cells['Name'].Value+' ('+[string]$r.Cells['ID'].Value+', '+[string]$r.Cells['Type'].Value+')'}
 }
 $script:memberCatalog=@{'Zones'=$z;'RX Groups'=$rx}
 $grids['Zones'].Invalidate();$grids['RX Groups'].Invalidate()
}
function Edit-Members($grid){
 [void]$grid.EndEdit()
 $row=$grid.CurrentRow
 if(-not $row -or $row.IsNewRow){throw 'Select an existing zone or receive group.'}
 $section=[string]$grid.Tag
 $isZone=$section -eq 'Zones'
 $memberKey=if($isZone){'Channel slots'}else{'Contact slots'}
 $itemName=if($isZone){'channels'}else{'group contacts'}
 $max=if($isZone){$script:zoneCapacity}else{32}
 if(-not $isZone -and [int]$row.Cells['Slot'].Value -in $script:protectedRxGroups){throw 'This extended P25 receive group is protected by the current codec.'}
 Refresh-MemberCatalog
 $catalog=$script:memberCatalog[$section]
 $pool=@(if($isZone){$catalog.Keys}else{foreach($r in $grids['Contacts'].Rows){if(-not $r.IsNewRow -and [string]$r.Cells['Type'].Value -eq 'Group' -and [string]$r.Cells['Slot'].Value -match '^[1-9][0-9]*$'){[string]$r.Cells['Slot'].Value}}})
 $pool=@($pool | Sort-Object {[int]$_} -Unique)
 $members=New-Object 'System.Collections.Generic.List[string]'
 foreach($id in ([string]$row.Cells[$memberKey].Value -split ',')){$id=$id.Trim();if($id){$members.Add($id)}}
 $dlg=New-Object Windows.Forms.Form
 $dlg.Text='Edit '+$section+' - '+[string]$row.Cells['Name'].Value
 $dlg.AccessibleName=$dlg.Text;$dlg.StartPosition='CenterParent'
 $dlg.Width=1100;$dlg.Height=720;$dlg.MinimumSize=New-Object Drawing.Size(760,520);$dlg.Font=$form.Font;$dlg.AutoScaleMode='Dpi'
 $top=New-Object Windows.Forms.FlowLayoutPanel;$top.Dock='Top';$top.AutoSize=$true;$top.Padding=New-Object Windows.Forms.Padding(6)
 $nameLabel=New-Object Windows.Forms.Label;$nameLabel.Text='&Name:';$nameLabel.AutoSize=$true
 $nameBox=New-Object Windows.Forms.TextBox;$nameBox.Text=[string]$row.Cells['Name'].Value;$nameBox.AccessibleName='Zone or receive group name';$nameBox.MaxLength=16;$nameBox.Width=310
 $top.Controls.Add($nameLabel);$top.Controls.Add($nameBox)
 $layout=New-Object Windows.Forms.TableLayoutPanel;$layout.Dock='Fill';$layout.ColumnCount=3;$layout.RowCount=1;$layout.Padding=New-Object Windows.Forms.Padding(8)
 [void]$layout.ColumnStyles.Add((New-Object Windows.Forms.ColumnStyle('Percent',50)))
 [void]$layout.ColumnStyles.Add((New-Object Windows.Forms.ColumnStyle('AutoSize')))
 [void]$layout.ColumnStyles.Add((New-Object Windows.Forms.ColumnStyle('Percent',50)))
 [void]$layout.RowStyles.Add((New-Object Windows.Forms.RowStyle('Percent',100)))
 $left=New-Object Windows.Forms.TableLayoutPanel;$left.Dock='Fill';$left.RowCount=3;$left.ColumnCount=1
 [void]$left.RowStyles.Add((New-Object Windows.Forms.RowStyle('AutoSize')))
 [void]$left.RowStyles.Add((New-Object Windows.Forms.RowStyle('AutoSize')))
 [void]$left.RowStyles.Add((New-Object Windows.Forms.RowStyle('Percent',100)))
 $leftLabel=New-Object Windows.Forms.Label;$leftLabel.Text='Available '+$itemName;$leftLabel.AutoSize=$true
 $filter=New-Object Windows.Forms.TextBox;$filter.Dock='Top';$filter.AccessibleName='Filter available '+$itemName+' by number or name'
 $available=New-Object Windows.Forms.ListBox;$available.Dock='Fill';$available.SelectionMode='MultiExtended';$available.IntegralHeight=$false;$available.HorizontalScrollbar=$true;$available.AccessibleName='Available '+$itemName
 $left.Controls.Add($leftLabel,0,0);$left.Controls.Add($filter,0,1);$left.Controls.Add($available,0,2)
 $middle=New-Object Windows.Forms.FlowLayoutPanel;$middle.FlowDirection='TopDown';$middle.WrapContents=$false;$middle.AutoSize=$true;$middle.Dock='Fill';$middle.Padding=New-Object Windows.Forms.Padding(8)
 $right=New-Object Windows.Forms.TableLayoutPanel;$right.Dock='Fill';$right.RowCount=3;$right.ColumnCount=1
 [void]$right.RowStyles.Add((New-Object Windows.Forms.RowStyle('AutoSize')))
 [void]$right.RowStyles.Add((New-Object Windows.Forms.RowStyle('Percent',100)))
 [void]$right.RowStyles.Add((New-Object Windows.Forms.RowStyle('AutoSize')))
 $rightLabel=New-Object Windows.Forms.Label;$rightLabel.Text='Selected '+$itemName+' (radio order)';$rightLabel.AutoSize=$true
 $chosen=New-Object Windows.Forms.ListBox;$chosen.Dock='Fill';$chosen.SelectionMode='MultiExtended';$chosen.IntegralHeight=$false;$chosen.HorizontalScrollbar=$true;$chosen.AccessibleName='Selected '+$itemName+' in programmed order'
 $count=New-Object Windows.Forms.Label;$count.AutoSize=$true;$count.AccessibleName='Members count'
 $right.Controls.Add($rightLabel,0,0);$right.Controls.Add($chosen,0,1);$right.Controls.Add($count,0,2)
 $refresh={
  param([string[]]$restore)
  $available.BeginUpdate();$chosen.BeginUpdate()
  try{
   $available.Items.Clear();$chosen.Items.Clear()
   $q=$filter.Text.Trim()
   foreach($id in $pool){if(-not $members.Contains($id) -and ($q.Length -eq 0 -or $catalog[$id].IndexOf($q,[StringComparison]::OrdinalIgnoreCase) -ge 0)){[void]$available.Items.Add($catalog[$id])}}
   foreach($id in $members){
    $caption=if($catalog.ContainsKey($id)){$catalog[$id]}else{$id+' - Missing slot (preserved)'}
    $idx=$chosen.Items.Add($caption)
    if($restore -contains $id){$chosen.SetSelected($idx,$true)}
   }
   $count.Text=$members.Count.ToString()+' of '+$max.ToString()+' members'
  }finally{$available.EndUpdate();$chosen.EndUpdate()}
 }.GetNewClosure()
 $add={
  $picked=@($available.SelectedItems | ForEach-Object {([string]$_ -split ' - ',2)[0]})
  if($picked.Count -eq 0){return}
  if($members.Count+$picked.Count -gt $max){[void][Windows.Forms.MessageBox]::Show($dlg,'The membership limit is '+$max+'. Select fewer items.','Members');return}
  foreach($id in $picked){if(-not $members.Contains($id)){$members.Add($id)}}
  & $refresh $picked
 }.GetNewClosure()
 $remove={
  $picked=@($chosen.SelectedIndices | ForEach-Object {[int]$_} | Sort-Object -Descending)
  foreach($i in $picked){$members.RemoveAt($i)}
  & $refresh
 }.GetNewClosure()
 $move={
  param([int]$direction)
  $indices=@($chosen.SelectedIndices | ForEach-Object {[int]$_} | Sort-Object)
  if(-not $indices.Count){return}
  if(($direction -lt 0 -and $indices[0] -eq 0) -or ($direction -gt 0 -and $indices[-1] -eq $members.Count-1)){return}
  $picked=@($indices | ForEach-Object {$members[$_]})
  if($direction -gt 0){[array]::Reverse($indices)}
  foreach($i in $indices){$j=$i+$direction;$tmp=$members[$i];$members[$i]=$members[$j];$members[$j]=$tmp}
  & $refresh $picked
 }.GetNewClosure()
 $btnAdd=New-Object Windows.Forms.Button;$btnAdd.Text='&Add selected';$btnAdd.AutoSize=$true;$btnAdd.AccessibleName='Add selected available items'
 $btnRemove=New-Object Windows.Forms.Button;$btnRemove.Text='&Remove selected';$btnRemove.AutoSize=$true;$btnRemove.AccessibleName='Remove selected members'
 $btnUp=New-Object Windows.Forms.Button;$btnUp.Text='Move &up';$btnUp.AutoSize=$true;$btnUp.AccessibleName='Move selected members up'
 $btnDown=New-Object Windows.Forms.Button;$btnDown.Text='Move &down';$btnDown.AutoSize=$true;$btnDown.AccessibleName='Move selected members down'
 $btnAdd.Add_Click({& $add}.GetNewClosure());$btnRemove.Add_Click({& $remove}.GetNewClosure())
 $btnUp.Add_Click({& $move -1}.GetNewClosure());$btnDown.Add_Click({& $move 1}.GetNewClosure())
 $available.Add_DoubleClick({& $add}.GetNewClosure());$chosen.Add_DoubleClick({& $remove}.GetNewClosure())
 $filter.Add_TextChanged({& $refresh}.GetNewClosure())
 $middle.Controls.Add($btnAdd);$middle.Controls.Add($btnRemove);$middle.Controls.Add($btnUp);$middle.Controls.Add($btnDown)
 $layout.Controls.Add($left,0,0);$layout.Controls.Add($middle,1,0);$layout.Controls.Add($right,2,0)
 $buttons=New-Object Windows.Forms.FlowLayoutPanel;$buttons.Dock='Bottom';$buttons.AutoSize=$true;$buttons.Padding=New-Object Windows.Forms.Padding(6)
 $save=New-Object Windows.Forms.Button;$save.Text='&Save members';$save.AutoSize=$true
 $cancel=New-Object Windows.Forms.Button;$cancel.Text='&Cancel';$cancel.DialogResult='Cancel';$cancel.AutoSize=$true
 $save.Add_Click({
  if([string]::IsNullOrWhiteSpace($nameBox.Text)){[void][Windows.Forms.MessageBox]::Show($dlg,'Enter a name for this record.','Members');return}
  if($members.Count -gt $max){[void][Windows.Forms.MessageBox]::Show($dlg,'Too many members.','Members');return}
  $dlg.DialogResult='OK';$dlg.Close()
 }.GetNewClosure())
 $buttons.Controls.Add($save);$buttons.Controls.Add($cancel)
 $dlg.Controls.Add($layout);$dlg.Controls.Add($top);$dlg.Controls.Add($buttons);$dlg.CancelButton=$cancel
 & $refresh
 $dlg.Add_Shown({$filter.Focus()}.GetNewClosure())
 $saved=$dlg.ShowDialog($form) -eq 'OK'
 if($saved){
  $row.Cells['Name'].Value=$nameBox.Text
  $row.Cells[$memberKey].Value=($members -join ',')
  $grid.Invalidate();$status.Text='Membership updated. Save BIN or write radio to commit.'
 }
 $dlg.Dispose();return $saved
}
function Edit-Details($grid){
 if($grid.Tag -in @('Zones','RX Groups')){[void](Edit-Members $grid);return}
 [void]$grid.EndEdit()
 $row=$grid.CurrentRow
 if(-not $row -or $row.IsNewRow){throw 'Select an existing record.'}
 $section=$tabcontrol.SelectedTab.Text
 $dialog=New-Object Windows.Forms.Form
 $dialog.Text='Edit '+$section+$(if($grid.Columns.Contains('Name')){' - '+[string]$row.Cells['Name'].Value}else{''})
 $dialog.AccessibleName=$dialog.Text
 $dialog.StartPosition='CenterParent';$dialog.Width=800;$dialog.Height=700;$dialog.MinimumSize=New-Object Drawing.Size(580,480);$dialog.Font=$form.Font
 $dialog.AutoScaleMode='Dpi'
 $fields=[ordered]@{};$slotChoices=@{}
 # All columns appear exactly once. Categorize channel settings; retain the generic editor for other records.
 $groups=[ordered]@{}
 if($section -eq 'Channels'){
  $groups['General']=@('Slot','Name','Mode','RX MHz','TX MHz','RX only','Power','Bandwidth','Timeout seconds')
  $groups['Analog / FM']=@('RX tone','TX tone','Squelch','VOX')
  $groups['Digital / P25 / DMR']=@('Subscriber ID override','RX code','TX code','P25 squelch','CC','TS','Contact','RX list','Bank','Direct mode','Roam')
  $groups['Paging / SelCall']=@('RIC','Baud','Monitor all','Use RIC banks','SelCall banks','SelCall TX bank')
  $groups['Other modes / options']=@('NXDN rate','URCALL','RPT1','RPT2','APRS','Zone scan skip','All scan skip','No beep','No eco')
 } elseif($section -eq 'Radio'){
  $groups['Radio identity']=@('Callsign','DMR ID','P25 Unit ID','Boot line 1','Boot line 2')
  $groups['Radio settings']=@('TeamTrack','Group hang','Private hang','ARS server','IP gateway','Call end tone','TOT warning tone','Battery tone','TX deny tone')
 } else {$groups['Settings']=@($grid.Columns | ForEach-Object {$_.Name})}
 $listed=@($groups.Values | ForEach-Object {$_})
 $extra=@($grid.Columns | Where-Object {$_.Name -notin $listed} | ForEach-Object {$_.Name})
 if($extra.Count){$groups['Additional settings']=$extra}
 $detailTabs=New-Object Windows.Forms.TabControl;$detailTabs.Dock='Fill';$detailTabs.AccessibleName='Record settings categories'
 $detailTabs.Multiline=$true
 foreach($group in $groups.Keys){
  $page=New-Object Windows.Forms.TabPage;$page.Text=$group
  $panel=New-Object Windows.Forms.TableLayoutPanel
  $panel.Dock='Fill';$panel.AutoScroll=$true;$panel.ColumnCount=2;$panel.AutoSize=$false
  $panel.Padding=New-Object Windows.Forms.Padding(12)
  [void]$panel.ColumnStyles.Add((New-Object Windows.Forms.ColumnStyle('Percent',45)))
  [void]$panel.ColumnStyles.Add((New-Object Windows.Forms.ColumnStyle('Percent',55)))
  $i=0
  foreach($key in $groups[$group]){
   if(-not $grid.Columns.Contains($key)){continue}
   $col=$grid.Columns[$key]
   $label=New-Object Windows.Forms.Label;$label.Text=$col.HeaderText;$label.AutoSize=$true;$label.Anchor='Left'
   $label.Margin=New-Object Windows.Forms.Padding(3,7,3,7)
   if($section -eq 'Channels' -and $key -eq 'Subscriber ID override'){$label.Text='Subscriber ID override (decimal; blank = radio ID)'}
   if($section -eq 'Channels' -and $key -eq 'RX code'){$label.Text='RX NAC (P25 hex) / RAN / DG-ID'}
   if($section -eq 'Channels' -and $key -eq 'TX code'){$label.Text='TX NAC (P25 hex) / RAN / DG-ID'}
   if($section -eq 'Channels' -and $key -eq 'Contact'){$label.Text='Destination contact slot (0 = none)'}
   if($section -eq 'Channels' -and $key -in @('RX tone','TX tone')){
    $input=New-Object Windows.Forms.ComboBox;$input.DropDownStyle='DropDown'
    [void]$input.Items.Add('')
    foreach($t in $script:ctcssTones){[void]$input.Items.Add($t)}
    foreach($t in $script:dcsCodes){[void]$input.Items.Add('D'+$t+'N');[void]$input.Items.Add('D'+$t+'I')}
    $input.Text=[string]$row.Cells[$key].Value
   } elseif($section -eq 'Channels' -and $key -in @('Contact','RX list','Bank','APRS')){
    $input=New-Object Windows.Forms.ComboBox;$input.DropDownStyle='DropDownList'
    $target=switch($key){'Contact'{'Contacts'} 'RX list'{'RX Groups'} 'Bank'{'Talkgroup Banks'} 'APRS'{'APRS'}}
    [void]$input.Items.Add('0 - None')
    $stored=[string]$row.Cells[$key].Value
    if(-not $stored){$stored='0'}
    $selected='0 - None'
    foreach($item in $grids[$target].Rows){
     if($item.IsNewRow){continue}
     $slot=[string]$item.Cells['Slot'].Value
     if($slot -notmatch '^[1-9][0-9]*$'){continue}
     $caption=$slot+' - '+[string]$item.Cells['Name'].Value
     if($key -eq 'Contact'){$caption+=' | '+[string]$item.Cells['Type'].Value+' '+[string]$item.Cells['ID'].Value}
     [void]$input.Items.Add($caption)
     if($slot -eq $stored){$selected=$caption}
    }
    if($stored -ne '0' -and $selected -eq '0 - None'){$selected=$stored+' - Stored reference';[void]$input.Items.Add($selected)}
    $input.SelectedItem=$selected;$slotChoices[$key]=$true
   } elseif($col -is [Windows.Forms.DataGridViewComboBoxColumn]){
    $input=New-Object Windows.Forms.ComboBox;$input.DropDownStyle='DropDownList'
    foreach($choice in $col.Items){[void]$input.Items.Add($choice)}
    $v=[string]$row.Cells[$key].Value
    if(-not $input.Items.Contains($v)){[void]$input.Items.Add($v)}
    $input.SelectedItem=$v
   } else{
    $input=New-Object Windows.Forms.TextBox;$input.Text=[string]$row.Cells[$key].Value
   }
   $input.AccessibleName=$label.Text;$input.Dock='Fill';$input.TabIndex=$i;$input.Enabled=-not ($col.ReadOnly -or $row.Cells[$key].ReadOnly)
   $panel.Controls.Add($label,0,$i);$panel.Controls.Add($input,1,$i);$fields[$key]=$input;$i++
  }
  $page.Controls.Add($panel)
  if($group -eq 'Digital / P25 / DMR'){
   $help=New-Object Windows.Forms.Label;$help.Dock='Top';$help.Height=60;$help.Text='Subscriber ID is the transmitted radio identity, not a destination ID. Edit contact and receive lists on their own tabs. Set NACs in hexadecimal, e.g. 316. Destination lists show slot, name and ID.';$help.AccessibleName=$help.Text
   $page.Controls.Add($help)
  }
  if($group -eq 'Analog / FM'){
   $help=New-Object Windows.Forms.Label;$help.Dock='Top';$help.Height=54;$help.Text='RX and TX tones are independent. Choose or type CTCSS in Hz (114.8), DCS (D115N or D115I), or leave blank for carrier squelch.';$help.AccessibleName=$help.Text
   $page.Controls.Add($help)
  }
  $detailTabs.TabPages.Add($page)
 }
 $buttons=New-Object Windows.Forms.FlowLayoutPanel;$buttons.Dock='Bottom';$buttons.AutoSize=$true
 $ok=New-Object Windows.Forms.Button;$ok.Text='&Apply';$ok.DialogResult='OK';$ok.AutoSize=$true
 $cancel=New-Object Windows.Forms.Button;$cancel.Text='&Cancel';$cancel.DialogResult='Cancel';$cancel.AutoSize=$true
 $buttons.Controls.Add($ok);$buttons.Controls.Add($cancel);$dialog.Controls.Add($detailTabs);$dialog.Controls.Add($buttons);$dialog.AcceptButton=$ok;$dialog.CancelButton=$cancel
 if($dialog.ShowDialog($form) -eq 'OK'){
  foreach($key in $fields.Keys){
   if($fields[$key].Enabled){
    $value=[string]$fields[$key].Text
    if($slotChoices.ContainsKey($key)){$value=($value -split ' - ',2)[0]}
    $row.Cells[$key].Value=$value
   }
  }
 }
 $dialog.Dispose()
}
function Find-Row($grid,[string]$query){
 if(-not $query){return}
 $start=if($grid.CurrentRow){$grid.CurrentRow.Index}else{-1}
 for($i=1;$i -le $grid.Rows.Count;$i++){
  $row=$grid.Rows[($start+$i)%$grid.Rows.Count]
  if($row.IsNewRow){continue}
  foreach($cell in $row.Cells){if(([string]$cell.FormattedValue).IndexOf($query,[StringComparison]::OrdinalIgnoreCase) -ge 0){$grid.ClearSelection();$grid.CurrentCell=$cell;$grid.Focus();return}}
 }
 $status.Text='No matching record.'
}
function Push-Snapshot($stack,[string]$path){
 $snapshot=Join-Path $work ([Guid]::NewGuid().ToString('N')+'.bin')
 Copy-Item -LiteralPath $path -Destination $snapshot
 $stack.Push($snapshot)
}
function Clear-History {$script:undo.Clear();$script:redo.Clear()}
function Selected-Slots($g){
 $slots=@(foreach($row in $g.SelectedRows){if(-not $row.IsNewRow){[string]$row.Cells['Slot'].Value}};foreach($cell in $g.SelectedCells){if(-not $cell.OwningRow.IsNewRow){[string]$cell.OwningRow.Cells['Slot'].Value}})
 if(-not $slots.Count -and $g.CurrentRow -and -not $g.CurrentRow.IsNewRow){$slots=@([string]$g.CurrentRow.Cells['Slot'].Value)}
 @($slots | Where-Object {$_ -match '^\d+$'} | Sort-Object -Unique)
}
function Invoke-RecordAction([string]$action){
 try{
  if($script:busy -or -not $script:loaded){return}
  $section=$tabcontrol.SelectedTab.Text;$g=$grids[$section]
  if($action -in @('undo','redo')){
   if($script:gridDirty){
    if($action -eq 'redo'){throw 'Save or undo the current grid edit first.'}
    if([Windows.Forms.MessageBox]::Show($form,'Undo uncommitted cell edits since the last record action?','Undo','YesNo','Question') -eq 'Yes'){Load-View;$script:dirty=$true}
    return
   }
   if($action -eq 'undo'){$from=$script:undo;$to=$script:redo}else{$from=$script:redo;$to=$script:undo}
   if(-not $from.Count){$status.Text='Nothing to '+$action;return}
   Push-Snapshot $to $script:current
   $snapshot=$from.Pop()
   Copy-Item -LiteralPath $snapshot -Destination $script:current -Force
   Load-View;$script:dirty=$true;$status.Text='Record '+$action+' complete. Radio unchanged.';return
  }
  if($action -eq 'details'){
   if($g.ReadOnly){throw 'This section contains an unsupported preserved record.'}
   Edit-Details $g;return
  }
  if($section -notin $recordTables -or $g.ReadOnly){throw 'This section does not support record changes.'}
  [void]$g.EndEdit()
  $slots=@(Selected-Slots $g)
  if($action -eq 'insert'){
   if($section -in @('Paging RICs','Selective Call','TeamTrack')){
    foreach($row in $g.Rows){
     $col=if($section -eq 'Paging RICs'){'Enabled'}elseif($section -eq 'Selective Call'){'Type'}else{'Allowed channel'}
     $unused=if($section -eq 'Paging RICs'){'No'}elseif($section -eq 'Selective Call'){'Disabled'}else{'None'}
     if([string]$row.Cells[$col].Value -eq $unused){$g.CurrentCell=$row.Cells[$col];$g.Focus();[void]$g.BeginEdit($true);return}
    }
    throw 'All slots are in use.'
   }
   Export-Edits
   $free=@((Run-Backend @('free',$script:desired,$section) 'Finding unused record slots...') | ConvertFrom-Json)
   if(-not $free.Count){throw 'No free record slots.'}
   Push-Snapshot $script:undo $script:desired;$script:redo.Clear()
   Copy-Item -LiteralPath $script:desired -Destination $script:current -Force
   Load-View
   $i=$g.Rows.Add();$row=$g.Rows[$i];$row.Cells['Slot'].Value=[string]$free[0];$row.Cells['Slot'].ReadOnly=$true
   if($section -eq 'Channels'){$row.Cells['Mode'].Value='FM';$row.Cells['RX only'].Value='Yes';$row.Cells['Bandwidth'].Value='12.5';$row.Cells['TS'].Value='1'}
   if($section -eq 'Contacts'){$row.Cells['Type'].Value='Group';$row.Cells['TS override'].Value='0'}
   if($section -eq 'DTMF Contacts'){$row.Cells['Code'].Value='0'}
   $g.CurrentCell=$row.Cells['Name'];$g.Focus();$script:dirty=$true;$script:gridDirty=$true;if($section -in @('Zones','RX Groups')){if(-not (Edit-Members $g)){$g.Rows.Remove($row)}}else{[void]$g.BeginEdit($true)};return
  }
  if($action -eq 'bulk'){
   if($slots.Count -lt 2){throw 'Select at least two records using Ctrl or Shift.'}
   $dlg=New-Object Windows.Forms.Form;$dlg.Text='Bulk edit '+$section;$dlg.Width=490;$dlg.Height=220;$dlg.StartPosition='CenterParent'
   $panel=New-Object Windows.Forms.FlowLayoutPanel;$panel.Dock='Fill';$panel.FlowDirection='TopDown';$panel.WrapContents=$false
   $field=New-Object Windows.Forms.ComboBox;$field.Width=400;$field.DropDownStyle='DropDownList';$field.AccessibleName='Field to set'
   foreach($col in $g.Columns){if(-not $col.ReadOnly -and $col.Name -notin @('Slot','Bank','Name','Members','Channel slots','Contact slots')){[void]$field.Items.Add($col.Name)}}
   if(-not $field.Items.Count){throw 'No bulk editable field.'}
   $field.SelectedIndex=0;$value=New-Object Windows.Forms.TextBox;$value.Width=400;$value.AccessibleName='New field value'
   $ok=New-Object Windows.Forms.Button;$ok.Text='Apply';$ok.DialogResult='OK';$cancel=New-Object Windows.Forms.Button;$cancel.Text='Cancel';$cancel.DialogResult='Cancel'
   $panel.Controls.Add($field);$panel.Controls.Add($value);$panel.Controls.Add($ok);$panel.Controls.Add($cancel);$dlg.Controls.Add($panel);$dlg.AcceptButton=$ok;$dlg.CancelButton=$cancel
   if($dlg.ShowDialog($form) -ne 'OK'){$dlg.Dispose();return}
   $key=$field.Text;$val=$value.Text;$dlg.Dispose()
   Export-Edits
   $model=Get-Content -LiteralPath $script:edited -Raw -Encoding UTF8 | ConvertFrom-Json
   foreach($r in @($model.$section)){if([string]$r.Slot -in $slots){$r.$key=$val}}
   $bulkJson=Join-Path $work 'bulk.json';$result=Join-Path $work 'record-result.bin'
   $model | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $bulkJson -Encoding UTF8
   [void](Run-Backend @('apply',$script:desired,$bulkJson,$result) 'Validating bulk edit...')
  }else{
   if($action -ne 'renumber' -and -not $slots.Count){throw 'Select one or more existing records first.'}
   if($action -eq 'delete' -and [Windows.Forms.MessageBox]::Show($form,('Delete '+$slots.Count+' selected record(s)? References will be cleaned. Any affected transmit permissions may be disabled.'),'Delete records','YesNo','Warning') -ne 'Yes'){return}
   Export-Edits
   $result=Join-Path $work 'record-result.bin'
   [void](Run-Backend @('manage',$script:desired,$section,$action,($slots -join ','),$result) 'Validating record changes and references...')
  }
  Push-Snapshot $script:undo $script:desired;$script:redo.Clear()
  Copy-Item -LiteralPath $result -Destination $script:current -Force
  Load-View;$script:dirty=$true;$status.Text='Record changes complete. Undo is available. Radio unchanged.'
 }catch{Show-Error $_}
}
function Refresh-Ports {
 try{$old=$port.Text;$port.Items.Clear();foreach($p in [IO.Ports.SerialPort]::GetPortNames()){[void]$port.Items.Add($p)};if($old){$port.Text=$old}elseif($port.Items.Count){$port.SelectedIndex=0};$status.Text='COM ports refreshed.'}catch{Show-Error $_}
}
function Edit-Startup {
 if(-not $script:loaded -or $script:busy){$status.Text='Read the radio or open a codeplug first.';return}
 try {
  Export-Edits
  $original=Join-Path $work 'splash-original.bin'
  Copy-Item -LiteralPath $script:desired -Destination $original -Force
  $script:splashStage=Join-Path $work 'splash-stage.bin'
  $script:splashNext=Join-Path $work 'splash-next.bin'
  $script:splashPreview=Join-Path $work 'splash-preview.bmp'
  $script:splashRaw=Join-Path $work 'splash-rgba.bin'
  Copy-Item -LiteralPath $original -Destination $script:splashStage -Force
  $dialog=New-Object Windows.Forms.Form
  $dialog.Text='Startup image and text';$dialog.AccessibleName='Startup image and text editor'
  $dialog.StartPosition='CenterParent';$dialog.Size=New-Object Drawing.Size(700,680)
  $dialog.MinimumSize=New-Object Drawing.Size(540,550);$dialog.Font=$form.Font
  $dialog.AutoScaleMode='Dpi'
  $panel=New-Object Windows.Forms.FlowLayoutPanel
  $panel.Dock='Fill';$panel.FlowDirection='TopDown';$panel.WrapContents=$false;$panel.AutoScroll=$true
  $panel.Padding=New-Object Windows.Forms.Padding(12)
  $note=New-Object Windows.Forms.Label
  $note.AutoSize=$true;$note.MaximumSize=New-Object Drawing.Size(590,0)
  $note.Text='The radio displays either your custom image or the standard logo with two boot text lines. Remove the image to show the text. Image edits require RC2 firmware.'
  $panel.Controls.Add($note)
  $lines=@()
  foreach($n in @(1,2)){
   $label=New-Object Windows.Forms.Label;$label.Text="Boot text line ${n} (16 characters)";$label.AutoSize=$true;$panel.Controls.Add($label)
   $box=New-Object Windows.Forms.TextBox;$box.Width=390;$box.MaxLength=16;$box.AccessibleName=$label.Text
   $box.Text=[string]$grids['Radio'].Rows[0].Cells["Boot line $n"].Value
   $panel.Controls.Add($box);$lines+=,$box
  }
  $script:splashPicture=New-Object Windows.Forms.PictureBox
  $script:splashPicture.Size=New-Object Drawing.Size(240,240)
  $script:splashPicture.SizeMode='Zoom';$script:splashPicture.BackColor=[Drawing.Color]::Black
  $script:splashPicture.AccessibleName='Quantized startup image preview'
  $panel.Controls.Add($script:splashPicture)
  $script:splashLabel=New-Object Windows.Forms.Label;$script:splashLabel.AutoSize=$true
  $script:splashLabel.AccessibleName='Startup image status';$panel.Controls.Add($script:splashLabel)
  $actions=New-Object Windows.Forms.FlowLayoutPanel;$actions.AutoSize=$true;$actions.WrapContents=$true;$actions.Width=600
  $choose=New-Object Windows.Forms.Button;$choose.Text='&Import image';$choose.AutoSize=$true;$choose.AccessibleName='Import PNG JPEG BMP startup image'
  $choose.Add_Click({
   try {
    $picker=New-Object Windows.Forms.OpenFileDialog
    $picker.Filter='Images (*.png;*.jpg;*.jpeg;*.bmp)|*.png;*.jpg;*.jpeg;*.bmp'
    try {
     if($picker.ShowDialog() -ne 'OK'){return}
     $img=[Drawing.Image]::FromFile($picker.FileName)
     try {
      $canvas=New-Object Drawing.Bitmap(128,128)
      try {
       $graphics=[Drawing.Graphics]::FromImage($canvas)
       try {
        $graphics.Clear([Drawing.Color]::Transparent)
        $graphics.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $scale=[Math]::Min(128.0/$img.Width,128.0/$img.Height)
        $w=[Math]::Max(1,[int][Math]::Round($img.Width*$scale));$h=[Math]::Max(1,[int][Math]::Round($img.Height*$scale))
        $graphics.DrawImage($img,[int]((128-$w)/2),[int]((128-$h)/2),[int]$w,[int]$h)
       }finally{$graphics.Dispose()}
       $raw=New-Object byte[] 65536
       for($y=0;$y -lt 128;$y++){for($x=0;$x -lt 128;$x++){
        $pixel=$canvas.GetPixel($x,$y);$i=4*($y*128+$x)
        $raw[$i]=$pixel.R;$raw[$i+1]=$pixel.G;$raw[$i+2]=$pixel.B;$raw[$i+3]=$pixel.A
       }}
       [IO.File]::WriteAllBytes($script:splashRaw,$raw)
      }finally{$canvas.Dispose()}
     }finally{$img.Dispose()}
     [void](Run-Backend @('startup-image',$script:splashStage,'set',$script:splashRaw,$script:splashNext) 'Converting startup image...')
     Copy-Item -LiteralPath $script:splashNext -Destination $script:splashStage -Force
     Update-StartupPreview
    }finally{$picker.Dispose()}
   }catch{Show-Error $_}
  })
  $remove=New-Object Windows.Forms.Button;$remove.Text='&Restore logo / text';$remove.AutoSize=$true;$remove.AccessibleName='Remove custom image and restore standard startup screen'
  $remove.Add_Click({
   try{
    [void](Run-Backend @('startup-image',$script:splashStage,'reset','-',$script:splashNext) 'Removing custom image...')
    Copy-Item -LiteralPath $script:splashNext -Destination $script:splashStage -Force
    Update-StartupPreview
   }catch{Show-Error $_}
  })
  if($script:live -and $script:firmwareRead -ne 'RC2'){$choose.Enabled=$false;$remove.Enabled=$false}
  $actions.Controls.Add($choose);$actions.Controls.Add($remove);$panel.Controls.Add($actions)
  $buttons=New-Object Windows.Forms.FlowLayoutPanel;$buttons.AutoSize=$true;$buttons.Width=600
  $ok=New-Object Windows.Forms.Button;$ok.Text='&Apply';$ok.AutoSize=$true;$ok.DialogResult='OK'
  $cancel=New-Object Windows.Forms.Button;$cancel.Text='&Cancel';$cancel.AutoSize=$true;$cancel.DialogResult='Cancel'
  $buttons.Controls.Add($ok);$buttons.Controls.Add($cancel);$panel.Controls.Add($buttons)
  $dialog.Controls.Add($panel);$dialog.AcceptButton=$ok;$dialog.CancelButton=$cancel
  try{
   Update-StartupPreview
   if($dialog.ShowDialog($form) -eq 'OK'){
    $textFile=Join-Path $work 'splash-text.json'
    ConvertTo-Json -InputObject @([string]$lines[0].Text,[string]$lines[1].Text) | Set-Content -LiteralPath $textFile -Encoding UTF8
    [void](Run-Backend @('startup-text',$script:splashStage,$textFile,$script:splashNext) 'Validating startup text...')
    Push-Snapshot $script:undo $original;$script:redo.Clear()
    Copy-Item -LiteralPath $script:splashNext -Destination $script:current -Force
    Load-View;$script:dirty=$true;$status.Text='Startup changes staged. Save BIN or Write radio to commit them.'
   }
  }finally{
   if($script:splashPicture.Image){$script:splashPicture.Image.Dispose()}
   $dialog.Dispose()
  }
 }catch{Show-Error $_}
}
function Update-StartupPreview {
 if($script:splashPicture.Image){$script:splashPicture.Image.Dispose();$script:splashPicture.Image=$null}
 $script:splashLabel.Text=(Run-Backend @('startup-preview',$script:splashStage,$script:splashPreview) 'Reading startup image...').Trim()
 if(Test-Path -LiteralPath $script:splashPreview){
  $img=[Drawing.Image]::FromFile($script:splashPreview)
  try{$script:splashPicture.Image=New-Object Drawing.Bitmap($img)}finally{$img.Dispose()}
 }
}

function Read-Radio {
 if(-not (Confirm-Discard)){return}
 try{
  if(-not $port.Text){throw 'Choose a COM port'}
  $tmp=Join-Path $work 'read-temp.bin'
  $infoPath=Join-Path $work 'radio-info.json'
  [void](Run-Backend @('read',$port.Text,$tmp,$infoPath) 'Reading radio. Keep cable attached and radio on...')
  $backupRoot=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'HandiHam Backups'
  [void](New-Item -ItemType Directory -Force -Path $backupRoot)
  $save=Join-Path $backupRoot ('Read-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,6)+'.bin')
  Copy-Item -LiteralPath $tmp -Destination $save
  Copy-Item -LiteralPath $tmp -Destination $script:baseline -Force
  Copy-Item -LiteralPath $tmp -Destination $script:current -Force
  Load-View;Clear-History;$script:live=$true;$script:portRead=$port.Text
  $ri=Get-Content -LiteralPath $infoPath -Raw -Encoding UTF8 | ConvertFrom-Json
  $script:firmwareRead=$ri.handiham_version
  $status.Text='Radio '+$script:firmwareRead+' read. Backup saved to Documents\HandiHam Backups.'
  if($script:firmwareRead -in @('R15','R16')){[void][Windows.Forms.MessageBox]::Show($form,('Radio is '+$script:firmwareRead+'. Dedicated 512 bps requires RC1; background 512 is supported now.'),'HandiHam CPS compatibility','OK','Information')}
 }catch{Show-Error $_}
}
function New-Bin {
 if(-not (Confirm-Discard)){return}
 try{[void](Run-Backend @('blank',$script:current) 'Creating a blank offline codeplug...');$script:live=$false;Load-View;Clear-History;$status.Text='Blank offline codeplug. Write radio will read and back up the destination.'}catch{Show-Error $_}
}
function Open-Bin {
 if(-not (Confirm-Discard)){return}
 $dlg=New-Object Windows.Forms.OpenFileDialog;$dlg.Filter='HandiHam flat codeplug (*.bin)|*.bin|All files (*.*)|*.*'
 if($dlg.ShowDialog($form) -eq 'OK'){
  try{
   $tmp=Join-Path $work 'open-temp.bin';Copy-Item -LiteralPath $dlg.FileName -Destination $tmp -Force
   [void](Run-Backend @('view',$tmp,$script:json) 'Checking codeplug...')
   Copy-Item -LiteralPath $tmp -Destination $script:current -Force
   $script:live=$false;Load-View;Clear-History;$status.Text='Offline codeplug loaded. Write radio will read and back up the destination.'
  }catch{Show-Error $_}
 }
 $dlg.Dispose()
}
function Save-Bin {
 try{
  Export-Edits
  $dlg=New-Object Windows.Forms.SaveFileDialog;$dlg.Filter='HandiHam codeplug (*.bin)|*.bin';$dlg.DefaultExt='bin';$dlg.FileName='HandiHam-Codeplug.bin';$dlg.OverwritePrompt=$true
  if($dlg.ShowDialog($form) -eq 'OK'){Copy-Item -LiteralPath $script:desired -Destination $dlg.FileName -Force;Copy-Item -LiteralPath $script:desired -Destination $script:current -Force;Load-View;$status.Text='Saved '+$dlg.FileName}
  $dlg.Dispose()
 }catch{Show-Error $_}
}
function Write-Radio {
 try{
  if(-not $port.Text){throw 'Choose a COM port.'}
  Export-Edits
  if(-not $script:live -or ($port.Text -ne $script:portRead)){
   if([Windows.Forms.MessageBox]::Show($form,'Read and back up the connected radio, then apply this loaded codeplug? The destination callsign, global IDs and unrelated device settings are preserved. You will be asked separately about startup personalization. This replaces the destination programming records.','Program offline codeplug','YesNo','Warning') -ne 'Yes'){return}
   $tmp=Join-Path $work 'import-live.bin';$infoPath=Join-Path $work 'import-info.json'
   [void](Run-Backend @('read',$port.Text,$tmp,$infoPath) 'Reading destination radio without replacing the open codeplug...')
   $ri=Get-Content -LiteralPath $infoPath -Raw -Encoding UTF8 | ConvertFrom-Json
   $backupRoot=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'HandiHam Backups'
   [void](New-Item -ItemType Directory -Force -Path $backupRoot)
   Copy-Item -LiteralPath $tmp -Destination (Join-Path $backupRoot ('Import-read-'+[Guid]::NewGuid().ToString('N')+'.bin'))
   $startupChoice=[Windows.Forms.MessageBox]::Show($form,'Also copy the loaded codeplug startup image and both boot text lines? Yes replaces destination startup; No keeps its startup.','Startup personalization','YesNoCancel','Question')
   if($startupChoice -eq 'Cancel'){return}
   $merged=Join-Path $work 'import-merged.bin'
   $importArgs=@('import',$tmp,$script:desired,[string]$ri.handiham_version,$merged)
   if($startupChoice -eq 'Yes'){$importArgs+= '--startup'}
   [void](Run-Backend $importArgs 'Merging loaded programming records into the destination backup...')
   Copy-Item -LiteralPath $tmp -Destination $script:baseline -Force
   Copy-Item -LiteralPath $merged -Destination $script:desired -Force
   $script:firmwareRead=$ri.handiham_version
   $script:live=$false
  }
  if([Windows.Forms.MessageBox]::Show($form,'Write these validated changes to the radio? A fresh backup is saved and changed sectors are verified. Do not unplug during writing.','Confirm programming','YesNo','Warning') -ne 'Yes'){return}
  $backupRoot=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'HandiHam Backups';[void](New-Item -ItemType Directory -Force -Path $backupRoot)
  $save=Join-Path $backupRoot ('Before-write-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,6)+'.bin')
  [void](Run-Backend @('write',$port.Text,$script:baseline,$script:desired,$save) 'Checking radio, backing up, writing and verifying. Do not disconnect.')
  Copy-Item -LiteralPath $script:baseline -Destination $script:current -Force
  Load-View;Clear-History;$script:live=$true;$script:portRead=$port.Text;$status.Text='Verified write finished. Original codeplug is backed up.'
 }catch{Show-Error $_}
}
function Flash-Firmware {
 if($script:busy){return}
 if(-not (Confirm-Discard)){return}
 try{
  if($port.Text -notmatch '^COM\d+$'){throw 'Select the radio COM port first.'}
  $routeChoice=[Windows.Forms.MessageBox]::Show($form,"Upgrade a radio already running HandiHam/RadioFoundry?"+[Environment]::NewLine+[Environment]::NewLine+"Yes: normal running radio, preserve codec and back up first."+[Environment]::NewLine+"No: bootloader install/recovery with your own verified DM32 stock firmware."+[Environment]::NewLine+"Cancel: do nothing.",'DM32 Firmware Flasher','YesNoCancel','Question')
  if($routeChoice -eq 'Cancel'){return}
  $route=if($routeChoice -eq 'Yes'){'upgrade'}else{'bootloader'}
  $dlg=New-Object Windows.Forms.OpenFileDialog
  $dlg.Title='Select the raw DM32 RadioFoundry or HandiHam application BIN';$dlg.Filter='Firmware image (*.bin)|*.bin'
  if($dlg.ShowDialog($form) -ne 'OK'){$dlg.Dispose();return}
  $image=$dlg.FileName;$dlg.Dispose()
  $stock=''
  $args2=@('firmware','plan',$route,$image)
  if($route -eq 'bootloader'){
   $dlg=New-Object Windows.Forms.OpenFileDialog
   $dlg.Title='Choose your original VERIFIED Baofeng DM32 stock firmware for codec extraction';$dlg.Filter='Original firmware (*.bin)|*.bin'
   if($dlg.ShowDialog($form) -ne 'OK'){$dlg.Dispose();return}
   $stock=$dlg.FileName;$dlg.Dispose()
   $args2+=@('--stock',$stock)
  }
  $plan=Run-Backend $args2 'Validating the selected firmware; nothing is being written.'
  $info=$plan | ConvertFrom-Json
  $warning=if($route -eq 'upgrade'){"Keep the radio ON normally, battery charged, cable attached. This backs up program flash, stock calibration data and the HandiHam codeplug before writing."}else{"IMPORTANT: bootloader install erases the application and existing codec, then restores the codec from your verified stock file. Back up your existing codeplug and calibration independently BEFORE proceeding. This does not migrate the stock codeplug. When prompted, enter update mode."}
  $confirm="DM32 firmware: "+[IO.Path]::GetFileName($image)+[Environment]::NewLine+"Version: "+$info.git+[Environment]::NewLine+"SHA-256: "+$info.digest+[Environment]::NewLine+[Environment]::NewLine+$info.summary+[Environment]::NewLine+[Environment]::NewLine+$warning
  if([Windows.Forms.MessageBox]::Show($form,$confirm,'Confirm firmware flash','YesNo','Warning') -ne 'Yes'){return}
  if($route -eq 'bootloader'){
   if([Windows.Forms.MessageBox]::Show($form,"Switch off the DM32, hold PTT and SK1, then switch it on while holding both. Release the buttons when the update mode LED is on. Confirm only after your backups are complete.",'Enter DM32 update mode','OKCancel','Warning') -ne 'OK'){return}
  }
  $script:live=$false;$script:portRead=''
  $backupRoot=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'HandiHam Backups'
  $stamp=(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,6)
  $backup=Join-Path $backupRoot ('Firmware-'+$stamp)
  $log=Join-Path $backupRoot ('Firmware-'+$stamp+'.log')
  [void](New-Item -ItemType Directory -Force -Path $backupRoot)
  $flashArgs=@('firmware','flash',$route,$image,'--port',$port.Text,'--sha',[string]$info.digest,'--backup',$backup,'--log',$log)
  if($stock){$flashArgs+=@('--stock',$stock,'--stocksha',[string]$info.stock_digest)}
  [void](Run-Backend $flashArgs 'Firmware flash in progress. Do not unplug or switch off.' $log)
  $status.Text='Firmware restart and codec verified. Click Read radio for a fresh codeplug.'
  [void][Windows.Forms.MessageBox]::Show($form,("Firmware transferred and verified. Read radio again before editing. Log: "+$log),'DM32 Firmware Flasher')
 }catch{Show-Error $_}
}
function Resize-Text([int]$delta){
 $script:uiFont=[Math]::Max(10,[Math]::Min(24,$script:uiFont+$delta))
 $form.Font=New-Object Drawing.Font('Segoe UI',$script:uiFont);$menu.Font=$form.Font
 foreach($g in $grids.Values){$g.Font=$form.Font;$g.RowTemplate.Height=[int]($script:uiFont*2.5);foreach($r in $g.Rows){$r.Height=$g.RowTemplate.Height};$g.ColumnHeadersHeight=[int]($script:uiFont*3)}
}
[void](Add-Button 'Refresh ports' {Refresh-Ports})
[void](Add-Button 'Read radio' {Read-Radio})
[void](Add-Button 'Flash firmware' {Flash-Firmware})
[void](Add-Button 'Write radio' {Write-Radio})
[void](Add-Button 'Open BIN' {Open-Bin})
[void](Add-Button 'Save BIN' {Save-Bin})
[void](New-MenuItem $file '&New offline codeplug' 'Control,N' {New-Bin})
[void](New-MenuItem $file '&Open BIN' 'Control,O' {Open-Bin})
[void](New-MenuItem $file '&Save BIN as' 'Control,S' {Save-Bin})
[void](New-MenuItem $file 'E&xit' 'Alt,F4' {$form.Close()})
[void](New-MenuItem $radioMenu 'Start&up image and text' 'Control,Shift,I' {Edit-Startup})
[void](New-MenuItem $radioMenu '&Read radio' 'Control,R' {Read-Radio})
[void](New-MenuItem $radioMenu '&Write radio' 'Control,W' {Write-Radio})
[void](New-MenuItem $radioMenu '&Flash DM32 firmware' 'Control,Shift,F' {Flash-Firmware})
[void](New-MenuItem $editMenu '&Edit record details' 'Control,Enter' {Invoke-RecordAction 'details'})
[void](New-MenuItem $editMenu '&Add / Insert record' 'Control,Insert' {Invoke-RecordAction 'insert'})
[void](New-MenuItem $editMenu '&Duplicate selected' 'Control,D' {Invoke-RecordAction 'duplicate'})
[void](New-MenuItem $editMenu 'De&lete selected' 'Control,Delete' {Invoke-RecordAction 'delete'})
[void](New-MenuItem $editMenu 'Move &up' 'Alt,Up' {Invoke-RecordAction 'up'})
[void](New-MenuItem $editMenu 'Move do&wn' 'Alt,Down' {Invoke-RecordAction 'down'})
[void](New-MenuItem $editMenu '&Renumber' 'Control,Shift,R' {Invoke-RecordAction 'renumber'})
[void](New-MenuItem $editMenu '&Undo' 'Control,Z' {Invoke-RecordAction 'undo'})
[void](New-MenuItem $editMenu '&Redo' 'Control,Y' {Invoke-RecordAction 'redo'})
[void](New-MenuItem $editMenu '&Bulk edit' 'Control,B' {Invoke-RecordAction 'bulk'})
[void](New-MenuItem $viewMenu 'Larger text'  'Control,Add' {Resize-Text 2})
[void](New-MenuItem $viewMenu 'Smaller text' 'Control,Subtract' {Resize-Text -2})
$form.Controls.Add($tabcontrol);$form.Controls.Add($status);$form.Controls.Add($toolbar);$form.Controls.Add($menu)
$form.MainMenuStrip=$menu
$form.Add_FormClosing({param($s,$e) if($script:busy -or -not (Confirm-Discard)){$e.Cancel=$true}})
$form.Add_Shown({Refresh-Ports;$tabcontrol.SelectedIndex=1})
try{[void]$form.ShowDialog()}finally{Remove-Item -LiteralPath $work -Force -Recurse -ErrorAction SilentlyContinue}
