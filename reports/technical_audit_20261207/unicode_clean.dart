import 'dart:convert';
import 'package:unorm_dart/unorm_dart.dart' as unicode;
void main() {
  final text = 'İSTANBUL coffee';
  final clean = unicode.nfc(text.toLowerCase()).replaceAll(RegExp(r'[\u0640\u064b-\u0652\u0670]'), '');
  final words = RegExp(r'\p{L}+', unicode:true).allMatches(clean).map((m)=>m[0]!).join(' ');
  print(jsonEncode({'input':text,'lower':text.toLowerCase(),'clean':words}));
}
