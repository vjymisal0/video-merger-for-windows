# Code Signing (optional)

Unsigned installers trigger Windows SmartScreen: *"Windows protected your PC –
unknown publisher."* Users can still run it via **More info → Run anyway**, but a
signed build removes the warning and shows your verified publisher name.

Signing is **optional** and requires a paid certificate, so it is not part of the
automated build. This document is the recipe for when you obtain one.

## 1. Get a certificate
- **OV (Organization Validation)** — ~$150–250/yr. Builds SmartScreen reputation
  over time/downloads.
- **EV (Extended Validation)** — ~$250–400/yr, ships on a hardware token/HSM.
  Grants SmartScreen reputation immediately.

Vendors: DigiCert, Sectigo, SSL.com, GlobalSign.

## 2. Tooling
`signtool.exe` ships with the Windows SDK
(`C:\Program Files (x86)\Windows Kits\10\bin\<ver>\x64\signtool.exe`).

## 3. Sign manually
Sign the app exe **before** building the installer, then sign the installer:

```powershell
$signtool = "C:\Program Files (x86)\Windows Kits\10\bin\10.0.22621.0\x64\signtool.exe"
$ts = "http://timestamp.digicert.com"   # timestamp = signature stays valid after cert expires

# From a .pfx file:
& $signtool sign /f mycert.pfx /p <password> /fd SHA256 /tr $ts /td SHA256 `
    "dist\VideoMerger\VideoMerger.exe"

# ...build the installer with iscc..., then:
& $signtool sign /f mycert.pfx /p <password> /fd SHA256 /tr $ts /td SHA256 `
    "installer\Output\VideoMergerSetup.exe"

# Verify:
& $signtool verify /pa "installer\Output\VideoMergerSetup.exe"
```

(For an EV token, drop `/f /p` and use `/n "Your Publisher Name"` to select the
certificate from the token's store.)

## 4. Sign automatically during Inno Setup compile
Register a sign tool once in Inno Setup, then have the script call it. Add to the
`[Setup]` section of `installer/VideoMerger.iss`:

```
SignTool=mysigner
SignedUninstaller=yes
```

Define `mysigner` in Inno Setup (Tools → Configure Sign Tools) as:
```
"C:\...\signtool.exe" sign /f "C:\path\mycert.pfx" /p PASS /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 $f
```
Inno will then sign `VideoMergerSetup.exe` (and the embedded uninstaller) on every
compile.
```
