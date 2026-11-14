import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

class KinimodUpdateButton extends StatefulWidget {
  final String currentVersion;
  const KinimodUpdateButton({Key? key, required this.currentVersion}) : super(key: key);
  @override
  State<KinimodUpdateButton> createState() => _KinimodUpdateButtonState();
}

class _KinimodUpdateButtonState extends State<KinimodUpdateButton> {
  bool _checking = false;

  List<int> _version(String value) {
    final match = RegExp(r'^(\d+)\.(\d+)\.(\d+)(?:[+]([0-9]+))?$').firstMatch(value);
    if (match == null) throw const FormatException('Versão inválida');
    return List.generate(4, (index) => int.parse(match.group(index + 1) ?? '0'));
  }

  bool _newer(String latest) {
    final left = _version(latest);
    final right = _version(widget.currentVersion);
    for (var index = 0; index < left.length; index++) {
      if (left[index] != right[index]) return left[index] > right[index];
    }
    return false;
  }

  Future<void> _check() async {
    setState(() => _checking = true);
    final client = HttpClient()..connectionTimeout = const Duration(seconds: 15);
    try {
      final request = await client.getUrl(Uri.parse('https://acesso.remoto.api.br/kinimod/client-update.json'));
      request.followRedirects = false;
      final response = await request.close().timeout(const Duration(seconds: 20));
      if (response.statusCode != 200) throw const HttpException('Servidor indisponível');
      final text = await utf8.decodeStream(response).timeout(const Duration(seconds: 20));
      if (text.length > 65536) throw const FormatException('Resposta inválida');
      final data = jsonDecode(text) as Map<String, dynamic>;
      final latest = data['version'] as String;
      final available = _newer(latest);
      if (!mounted) return;
      final download = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: Text(available ? 'Atualização disponível' : 'Aplicativo atualizado'),
          content: Text(available
            ? 'Versão instalada: ${widget.currentVersion}\nNova versão: $latest\n\nBaixe a nova versão para continuar a instalação.'
            : 'Você está usando a versão ${widget.currentVersion}. Nenhuma versão mais recente foi publicada.'),
          actions: [
            TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Fechar')),
            if (available) TextButton(onPressed: () => Navigator.pop(context, true), child: const Text('Baixar atualização')),
          ],
        ),
      );
      if (download == true) {
        final platform = Platform.isAndroid ? 'android' : 'windows';
        final url = Uri.parse((data['downloads'] as Map<String, dynamic>)[platform] as String);
        if (url.scheme != 'https' || url.host != 'acesso.remoto.api.br' ||
            url.hasPort || url.userInfo.isNotEmpty || !url.path.startsWith('/kinimod/')) {
          throw const FormatException('Endereço de atualização inválido');
        }
        if (!await launchUrl(url, mode: LaunchMode.externalApplication)) {
          throw const HttpException('Não foi possível abrir o download');
        }
      }
    } catch (_) {
      if (mounted) {
        await showDialog<void>(
          context: context,
          builder: (context) => AlertDialog(
            title: const Text('Atualizações'),
            content: const Text('Não foi possível verificar as atualizações. Confira sua conexão e tente novamente.'),
            actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Fechar'))],
          ),
        );
      }
    } finally {
      client.close(force: true);
      if (mounted) setState(() => _checking = false);
    }
  }

  @override
  Widget build(BuildContext context) => OutlinedButton.icon(
    onPressed: _checking ? null : _check,
    icon: const Icon(Icons.system_update_alt),
    label: Text(_checking ? 'Verificando…' : 'Verificar atualizações'),
  );
}
