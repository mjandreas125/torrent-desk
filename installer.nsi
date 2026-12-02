Unicode true
!include "MUI2.nsh"

!define APP "Torrent Desk"
!define EXE "Torrent Desk.exe"
!define PROGID "TorrentDesk.File"
!define MAGNET_PROGID "TorrentDesk.Magnet"
!define CAPABILITIES "Software\TorrentDesk\Capabilities"
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\TorrentDesk"

Name "${APP}"
OutFile "release\TorrentDesk-Setup-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\Torrent Desk"
InstallDirRegKey HKCU "${UNINSTALL_KEY}" "InstallLocation"
RequestExecutionLevel user
VIProductVersion "0.2.1.0"
VIAddVersionKey "ProductName" "${APP}"
VIAddVersionKey "FileDescription" "${APP} Installer"
VIAddVersionKey "FileVersion" "0.2.1"
VIAddVersionKey "LegalCopyright" "Torrent Desk contributors"

!define MUI_ICON "assets\app.ico"
!define MUI_UNICON "assets\app.ico"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\${EXE}"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Section "Install"
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File /r "dist\Torrent Desk\*"
  File /oname=LICENSE.txt "LICENSE"
  SetOutPath "$INSTDIR\licenses"
  File "third_party\*"
  SetOutPath "$INSTDIR"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\${APP}.lnk" "$INSTDIR\${EXE}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "${APP}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "0.2.1"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\${EXE}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoRepair" 1

  WriteRegStr HKCU "Software\Classes\${PROGID}" "" "BitTorrent file"
  WriteRegStr HKCU "Software\Classes\${PROGID}\DefaultIcon" "" "$INSTDIR\${EXE},0"
  WriteRegStr HKCU "Software\Classes\${PROGID}\shell\open\command" "" '"$INSTDIR\${EXE}" "%1"'
  WriteRegStr HKCU "Software\Classes\.torrent\OpenWithProgids" "${PROGID}" ""
  WriteRegStr HKCU "Software\Classes\${MAGNET_PROGID}" "" "Magnet link"
  WriteRegStr HKCU "Software\Classes\${MAGNET_PROGID}" "URL Protocol" ""
  WriteRegStr HKCU "Software\Classes\${MAGNET_PROGID}\DefaultIcon" "" "$INSTDIR\${EXE},0"
  WriteRegStr HKCU "Software\Classes\${MAGNET_PROGID}\shell\open\command" "" '"$INSTDIR\${EXE}" "%1"'
  WriteRegStr HKCU "${CAPABILITIES}" "ApplicationName" "${APP}"
  WriteRegStr HKCU "${CAPABILITIES}" "ApplicationDescription" "Download and seed torrents"
  WriteRegStr HKCU "${CAPABILITIES}\FileAssociations" ".torrent" "${PROGID}"
  WriteRegStr HKCU "${CAPABILITIES}\UrlAssociations" "magnet" "${MAGNET_PROGID}"
  WriteRegStr HKCU "Software\RegisteredApplications" "${APP}" "${CAPABILITIES}"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  Delete "$SMPROGRAMS\${APP}.lnk"
  DeleteRegValue HKCU "Software\RegisteredApplications" "${APP}"
  DeleteRegValue HKCU "Software\Classes\.torrent\OpenWithProgids" "${PROGID}"
  DeleteRegKey HKCU "${CAPABILITIES}"
  DeleteRegKey HKCU "Software\Classes\${PROGID}"
  DeleteRegKey HKCU "Software\Classes\${MAGNET_PROGID}"
  DeleteRegKey HKCU "${UNINSTALL_KEY}"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
  Delete "$INSTDIR\${EXE}"
  Delete "$INSTDIR\LICENSE.txt"
  Delete "$INSTDIR\licenses\NOTICE.md"
  Delete "$INSTDIR\licenses\LGPL-3.0.txt"
  Delete "$INSTDIR\licenses\GPL-3.0.txt"
  Delete "$INSTDIR\licenses\libtorrent.txt"
  Delete "$INSTDIR\licenses\CPython.txt"
  RMDir "$INSTDIR\licenses"
  RMDir /r "$INSTDIR\TorrentDesk.runtime"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
