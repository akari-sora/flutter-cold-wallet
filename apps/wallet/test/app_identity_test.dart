import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:wallet/ffi/wallet_ffi_service.dart';
import 'package:wallet/main.dart';

// The store listing, the privacy policy and the launcher must name the same app.
const _name = 'FCW Watch';

class _UnavailableCore implements WalletFfiService {
  @override
  int init() => -1;
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  test('the Android launcher shows the store name', () {
    final manifest =
        File('android/app/src/main/AndroidManifest.xml').readAsStringSync();
    expect(RegExp(r'android:label="([^"]*)"').firstMatch(manifest)?.group(1),
        _name);
  });

  // The public source snapshot ships the Android runner only, so the iOS
  // check runs where ios/Runner exists and is reported as skipped elsewhere.
  final plist = File('ios/Runner/Info.plist');
  test('the iOS home screen shows the store name', () {
    expect(
        RegExp(r'<key>CFBundleDisplayName</key>\s*<string>([^<]*)</string>')
            .firstMatch(plist.readAsStringSync())
            ?.group(1),
        _name);
  },
      skip: plist.existsSync()
          ? false
          : 'ios/Runner/Info.plist is not part of this source tree');

  testWidgets('the task switcher shows the store name', (tester) async {
    await tester
        .pumpWidget(ColdWalletWatchApp(ffiOverride: _UnavailableCore()));
    expect(tester.widget<MaterialApp>(find.byType(MaterialApp)).title, _name);
  });
}
