"""Add an explicit update check to Windows/Android custom-client settings."""
import argparse
import shutil
from pathlib import Path

def patch(root):
    lib = root / 'flutter/lib'
    target = lib / 'common/widgets/kinimod_update.dart'
    shutil.copyfile(Path(__file__).with_name('kinimod_updates.dart'), target)
    desktop = lib / 'desktop/pages/desktop_setting_page.dart'
    text = desktop.read_text()
    marker = "import '../../common/widgets/kinimod_update.dart';"
    if marker not in text:
        text = marker + '\n' + text
    anchor = "              SelectionArea(\n                  child: Text('${translate('Build Date')}: $buildDate')"
    replacement = "              KinimodUpdateButton(currentVersion: version),\n" + anchor
    if 'KinimodUpdateButton(currentVersion: version)' not in text:
        if text.count(anchor) != 1:
            raise RuntimeError('Desktop About screen changed')
        text = text.replace(anchor, replacement)
    text = text.replace("if (!isWeb && !bind.isCustomClient())", "if (!isWeb)")
    desktop.write_text(text)
    mobile = lib / 'mobile/pages/settings_page.dart'
    text = mobile.read_text()
    if marker not in text:
        text = marker + '\n' + text
    anchor = '          title: Text(translate("About")),\n          tiles: ['
    replacement = anchor + """
            SettingsTile(
              title: KinimodUpdateButton(currentVersion: version),
              leading: const Icon(Icons.system_update_alt),
            ),"""
    if 'KinimodUpdateButton(currentVersion: version)' not in text:
        if text.count(anchor) != 1:
            raise RuntimeError('Mobile About screen changed')
        text = text.replace(anchor, replacement)
    text = text.replace("if (!bind.isCustomClient()) {\n      enhancementsTiles.add(", "if (true) {\n      enhancementsTiles.add(")
    mobile.write_text(text)
    pubspec = lib.parent / 'pubspec.yaml'
    original = pubspec.read_text()
    import re
    cargo = (root / 'Cargo.toml').read_text()
    version = re.search(r'^version = "([^"]+)"', cargo, re.M).group(1)
    build = 1072 if version == '1.5.4' else 1071
    updated, count = re.subn(r'^version:.*$', f'version: {version}+{build}', original, count=1, flags=re.M)
    if count != 1:
        raise RuntimeError('Flutter version field not found')
    pubspec.write_text(updated)
    components = root / 'res/msi/Package/Components/RustDesk.wxs'
    if components.exists():
        text = components.read_text()
        if 'KinimodEnableService' not in text:
            text = text.replace('<InstallExecuteSequence>', '''<CustomAction Id="KinimodEnableService" Property="STOP_SERVICE" Value="N" Return="check" />
        <InstallExecuteSequence>
            <Custom Action="KinimodEnableService" Before="CreateStartService.SetParam" Condition="NOT REMOVE~=&quot;ALL&quot;" />''', 1)
            components.write_text(text)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--rustdesk-root', type=Path, required=True)
    patch(parser.parse_args().rustdesk_root)
