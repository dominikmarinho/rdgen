"""Keep Kotlin/JNI class names stable when customizing the Android application ID."""
import argparse
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ANDROID = '{http://schemas.android.com/apk/res/android}'
PACKAGE = 'com.carriez.flutter_hbb'


def patch(root):
    source = root / 'flutter/android/app/src'
    components = 0
    for manifest in source.rglob('AndroidManifest.xml'):
        text = manifest.read_text()
        def qualify(match):
            nonlocal components
            name = match.group(1)
            path = source / 'main/kotlin' / Path(*PACKAGE.split('.')) / (name + '.kt')
            if not path.exists():
                raise RuntimeError('Component source missing: ' + name)
            if not re.search(r'^package ' + re.escape(PACKAGE) + r'\s*$', path.read_text(), re.M):
                raise RuntimeError('Kotlin package changed for ' + name)
            components += 1
            return 'android:name="' + PACKAGE + '.' + name + '"'
        text = re.sub(r'android:name="\.([A-Za-z][A-Za-z0-9_]*)"', qualify, text)
        manifest.write_text(text)
    main = ET.parse(source / 'main/AndroidManifest.xml').getroot()
    app = main.find('application')
    if app is None or app.get(ANDROID+'name') != PACKAGE+'.MainApplication':
        raise RuntimeError('MainApplication is not correctly qualified')
    expected = {'MainActivity','MainApplication','MainService','InputService',
                'BootReceiver','FloatingWindowService','PermissionRequestTransparentActivity'}
    actual = {element.get(ANDROID+'name','').removeprefix(PACKAGE+'.')
              for element in app.iter() if element.tag in ('application','activity','service','receiver')}
    if not expected.issubset(actual):
        raise RuntimeError('Missing Android components: '+str(expected-actual))
    print('Android component class names verified; qualified', components, 'references')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--rustdesk-root',required=True,type=Path)
    patch(parser.parse_args().rustdesk_root)
